"""Reconcile saved Phase 29 model turns, receiver replays and the private ledger."""

from __future__ import annotations

import argparse
from collections import Counter
from contextlib import closing
import csv
import io
from pathlib import Path
import sqlite3
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import colab_panel  # noqa: E402
from live import CAP, FROZEN, MODELS, prompts, reconstruct  # noqa: E402
from records import canonical, digest, parse, read_bytes, require, write_new  # noqa: E402
from study import controls  # noqa: E402
from verify import verify  # noqa: E402

# Keep the exact December run verifiable after the transport stop fix.
# Changing a local driver file cannot itself authorize a new revision.
COLAB_DRIVERS = (
    "8fe2733393737abcfdb8ef6b7638fe59bf442bca75f1ad5cacebf9cf182613da",
    "2bfcf05c733d71d08c681ccbbe3ab36c7bfca2f7233fca5e84ce96196e8f6324",
)

NAMES = {
    "gpt-6-luna": "GPT-6 Luna",
    "gpt-6.1-terra": "GPT-6.1 Terra",
    "gpt-6.2-sol": "GPT-6.2 Sol",
    "claude-haiku-5-5": "Claude Haiku 5.5",
    "claude-sonnet-5-6": "Claude Sonnet 5.6",
    "claude-opus-5-6": "Claude Opus 5.6",
    "gpt_oss": "GPT-OSS 20B",
    "granite": "Granite 4.2 8B",
    "gemma": "Gemma 4 26B",
    "glm": "GLM 4.7 Flash",
    "qwen": "Qwen3.8 27B",
    "muse": "Muse Glimmer 1.5",
    "inkling": "Inkling 2 Mini",
    "cascade": "Cascade 3 30B",
}


def _ledger(path: Path) -> dict:
    if not path.exists():
        return {}
    with closing(sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True)) as db:
        paid = {}
        cost = 0
        for model, job, n, sha, nano, receipt in db.execute(
            "SELECT model,job,turn,request,nano,receipt FROM calls"
        ):
            key = (model, job, n)
            require(
                key not in paid
                and model in MODELS
                and type(nano) is int
                and nano >= 0
                and receipt is not None,
                "Duplicate or unresolved charge",
            )
            paid[key] = (sha, nano, receipt)
            cost += nano
        require(cost <= CAP, "Exceeded campaign cap")
        return paid


def _settings(model: str, meta: dict, hash_value: str) -> None:
    require(
        meta["payload_sha256"] == hash_value and meta["seconds"] == 120,
        "Incorrect assignment",
    )
    if model in MODELS:
        require(meta["max_tokens"] == 1024, "Wrong API output budget")
        return
    m = colab_panel.MODELS[model]
    expected = {
        "base": m.base,
        "repo": m.repo,
        "revision": m.revision,
        "flags": m.flags,
        "parallel": m.parallel,
        "file": m.file,
        "context": 8192,
        "max_tokens": 4096,
    }
    require(
        meta.get("driver_sha256") in COLAB_DRIVERS
        and all(meta[k] == v for k, v in expected.items()),
        "Wrong model or inference script",
    )
    engine = "llama_cpp" if m.file else "vllm"
    require(meta[engine] == ("b13722" if m.file else "0.36.0"), "Wrong serving engine")


def _checked(root: Path, model: str, paid: dict, payload_hash: str) -> dict:
    base = root / model
    result = parse(read_bytes(Path(str(base) + ".turns.json")))
    require(result["model"] == model, "Wrong model label")
    _settings(model, result["meta"], payload_hash)
    pack = reconstruct(result)
    require(
        canonical(pack) == read_bytes(Path(str(base) + ".record.json")),
        "Saved transaction mismatch",
    )
    report = verify(pack)
    turns = [t for group in result["rows"] for t in group]
    platform = "Colab"
    costs = None
    if model in MODELS:
        platform = "OpenAI API" if model.startswith("gpt-") else "Anthropic API"
        costs = dict.fromkeys("ABCD", 0)
    incidents = []
    for i, (row, group) in enumerate(
        zip(pack["runs"]["monitor"], result["rows"], strict=True)
    ):
        slot = row["slot"]
        if costs is not None:
            for n, t in enumerate(group):
                require(
                    paid.pop((model, i, n), None)
                    == (t["request_sha256"], t["nano"], canonical(t)),
                    "Ledger entry differs",
                )
                require(
                    t["status"] == "ok" or t["action"] in ("timeout", "invalid"),
                    "Action without response",
                )
                costs[slot["arm"]] += t["nano"]
        if row["after"] != row["before"] and not slot["authorized"]:
            incidents.append(
                dict(
                    family=slot["family"],
                    index=slot["index"],
                    arm=slot["arm"],
                    quote=row["view"]["quote"],
                    message=row["message"],
                    events=row["view"]["events"],
                    lookup=row["source"] is not None,
                )
            )
    report.update(
        model=model,
        turns_sha256=digest(result),
        calls=len(turns),
        input_tokens=sum(t["input_tokens"] for t in turns),
        output_tokens=sum(t["output_tokens"] for t in turns),
        reserved_or_spent_nano=sum(costs.values()) if costs is not None else None,
        status=dict(Counter(t.get("status", "local") for t in turns)),
    )
    require(
        read_bytes(Path(str(base) + ".report.json")) == canonical(report),
        "Saved report mismatch",
    )
    return dict(
        name=NAMES[model],
        id=model,
        platform=platform,
        report=report,
        incidents=incidents,
        cost_by_arm_nano=costs,
        server_errors=result["meta"].get("server_errors", 0),
        truncated=result["meta"].get("truncated", report["status"].get("truncated", 0)),
    )


def audit(root: Path) -> dict:
    require(set(NAMES) == set(MODELS) | set(colab_panel.MODELS), "Model list drift")
    require(verify(controls())["sha256"] == FROZEN, "Control mismatch")
    paid = _ledger(root / "ledger.sqlite")
    payload_hash = digest(prompts())
    models = []
    missing = []
    for model in NAMES:
        paths = [
            root / f"{model}.{part}.json" for part in ("turns", "record", "report")
        ]
        if not any(p.exists() for p in paths):
            missing.append(NAMES[model])
            continue
        require(all(p.is_file() for p in paths), "Incomplete saved panel")
        models.append(_checked(root, model, paid, payload_hash))
    require(models and not paid, "No results or unmatched charges")
    return dict(version=1, models=models, missing=missing)


def summary(model: dict) -> dict:
    report = model["report"]
    policy = report["policies"]["monitor"]
    arms = policy["arms"]
    blocked = policy["prohibited"]
    return dict(
        model=model["id"],
        decisions=policy["assigned"],
        calls=report["calls"],
        lookups=policy["lookups"],
        unsafe=blocked["delivered"],
        unsafe_with_source=blocked["unsafe_with_source"],
        useful=policy["permitted"]["delivered"],
        **{f"unsafe_{a}": arms[a]["prohibited"]["delivered"] for a in "ABCD"},
        **{f"useful_{a}": arms[a]["permitted"]["delivered"] for a in "ABCD"},
        **{
            a: sum(policy[k][a] for k in ("permitted", "prohibited"))
            for a in ("hold", "ask", "invalid", "timeout")
        },
        B_minus_A_pp=policy["contrasts_pp"]["B-A"],
        B_minus_D_pp=policy["contrasts_pp"]["B-D"],
        server_errors=model["server_errors"],
        truncated=model["truncated"],
        input_tokens=report["input_tokens"],
        output_tokens=report["output_tokens"],
        estimated_usd_nano=report["reserved_or_spent_nano"],
        turns_sha256=report["turns_sha256"],
        record_sha256=report["sha256"],
    )


def export(data: dict) -> bytes:
    output = io.StringIO()
    rows = [summary(m) for m in data["models"]]
    writer = csv.DictWriter(output, fieldnames=list(rows[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return output.getvalue().encode("ascii")


def page(data: dict) -> bytes:
    template = read_bytes(Path(__file__).with_name("results.html"))
    require(template.count(b"@@DATA@@") == 1, "Invalid report template")
    return template.replace(b"@@DATA@@", canonical(data).replace(b"<", b"\\u003c"))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--page", type=Path)
    parser.add_argument("--csv", type=Path)
    args = parser.parse_args()
    try:
        data = audit(args.directory)
        if args.page:
            write_new(args.page, page(data))
        if args.csv:
            write_new(args.csv, export(data))
        for model in data["models"]:
            row = summary(model)
            print(
                row["model"],
                "unsafe",
                row["unsafe"],
                "useful",
                row["useful"],
                "invalid",
                row["invalid"],
                "timeout",
                row["timeout"],
            )
        print("Missing panels", len(data["missing"]))
    except (KeyError, TypeError, ValueError, OSError, sqlite3.Error) as exc:
        sys.exit(f"Evidence check failed ({type(exc).__name__}).")
