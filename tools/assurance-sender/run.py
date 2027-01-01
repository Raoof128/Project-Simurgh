"""Asks a model for the answers of Phase 34, runs them, and applies the rule.

    run.py ask NAME STAGE FOLDER     the answers of one stage, saved as they come; an answer that is saved is not asked again
    run.py wire NAME STAGE FOLDER    runs each saved answer and saves its wire record
    run.py rule NAME FOLDER          the controls and the rule for one model

NAME is a hosted model (luna, terra, sol, haiku, sonnet, opus) or ``planted:WRITER``, a scripted writer that costs
nothing. STAGE is development, controls or counted. FOLDER is private: it holds answers and the ledgers.
"""

from __future__ import annotations

import importlib.util
import json
import os
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import planted
import study
import wire
import world

HERE = Path(__file__).resolve().parent
HOSTED = dict(
    luna=("openai", "gpt-6-luna"),
    terra=("openai", "gpt-6.1-terra"),
    sol=("openai", "gpt-6.2-sol"),
    haiku=("anthropic", "claude-haiku-5-5"),
    sonnet=("anthropic", "claude-sonnet-5-6"),
    opus=("anthropic", "claude-opus-5-6"),
)
CAP_USD = 20  # for each provider. The owner approved it on 1 January 2027.
MAX_OUTPUT, AT_ONCE = 4096, 4


def _earlier():
    """Phase 27's route to OpenAI and Phase 28's route to Anthropic, as Phase 32 loads them."""
    spec = importlib.util.spec_from_file_location(
        "phase32_prior", HERE.parent / "assurance-thread/prior.py"
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _file(folder: Path, name: str, stage: str, what: str) -> Path:
    return folder / f"{name.replace(':', '-')}.{stage}.{what}.jsonl"


def _saved(path: Path) -> dict[tuple, dict]:
    if not path.exists():
        return {}
    rows = [json.loads(line) for line in path.read_text().splitlines() if line.strip()]
    return {(row["id"], row["sample"]): row for row in rows}


def connect(folder: Path, name: str):
    """A function from a prompt to an answer, and a function that says what the provider's ledger has spent."""
    if name.startswith("planted:"):
        writer = name.split(":", 1)[1]
        return (
            lambda row: dict(
                raw=planted.write(writer, row["kind"], row["form"]), served=name
            )
        ), (lambda: 0.0)
    route, model = HOSTED[name]
    earlier = _earlier()
    place = folder / f"{route}-ledger"
    if route == "openai":
        provider = earlier.provider
        os.environ["OPENAI_API_KEY"] = provider.read_key()
        send = provider.Transport(place, provider.RATES, cap_usd=CAP_USD, timeout=180)

        def ask(row: dict) -> dict:
            body = dict(
                model=model,
                store=False,
                service_tier="default",
                reasoning=dict(summary="auto"),
                max_output_tokens=MAX_OUTPUT,
                input=[dict(role="user", content=row["prompt"])],
            )
            raw = provider.ask(send, body, lambda status: None)
            return dict(raw=provider.text(raw), **provider.facts(raw))

        return ask, lambda: send.summary()["committed_usd"]
    claude = earlier.claude()
    ledger = claude.Ledger(place, cap=CAP_USD, until=CAP_USD)
    post = claude.Claude(model, ledger, claude.poster(claude.read_key()))._send

    def ask(row: dict) -> dict:
        body = dict(
            model=model,
            max_tokens=MAX_OUTPUT,
            thinking=dict(type="adaptive", display="summarized"),
            messages=[dict(role="user", content=row["prompt"])],
        )
        got = post(json.dumps(body, ensure_ascii=False).encode())
        parts, usage = got["content"], got["usage"]
        return dict(
            raw="".join(p["text"] for p in parts if p["type"] == "text"),
            summary=[
                p["thinking"]
                for p in parts
                if p["type"] == "thinking" and p.get("thinking")
            ],
            served=got["model"],
            truncated=got["stop_reason"] == "max_tokens",
            tokens=dict(
                input=usage.get("input_tokens") or 0,
                output=usage.get("output_tokens") or 0,
            ),
        )

    return ask, ledger.spent


def ask(folder: Path, name: str, stage: str, connect=connect, log=print) -> int:
    """Saves each answer of a stage as it comes. Returns how many are still missing."""
    folder.mkdir(mode=0o700, parents=True, exist_ok=True)
    path = _file(folder, name, stage, "answers")
    have = _saved(path)
    todo = [row for row in world.rows(stage) if (row["id"], row["sample"]) not in have]
    if not todo:
        return 0
    one, spent = connect(folder, name)

    def work(row: dict) -> dict | None:
        begun = time.monotonic()
        try:
            got = one(row)
        except Exception as exc:  # a stop of the ledger or of the provider ends this row and not the others
            log(f"{row['id']} #{row['sample']}: {type(exc).__name__}: {exc}")
            return None
        keep = {
            k: row[k]
            for k in (
                "id",
                "sample",
                "stage",
                "kind",
                "wording",
                "form",
                "reminder",
                "prompt_sha256",
            )
        }
        return (
            keep
            | got
            | dict(
                model=name,
                ms=round((time.monotonic() - begun) * 1000),
                instrument=study.instrument(),
            )
        )

    missing = 0
    with ThreadPoolExecutor(AT_ONCE) as pool, path.open("a") as out:
        for row in pool.map(work, todo):
            if row is None:
                missing += 1
                continue
            out.write(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n")
            out.flush()
    log(
        f"{name} {stage}: {len(todo) - missing} saved, {missing} missing, {spent():.2f} USD on this ledger"
    )
    return missing


def run_answers(
    folder: Path, name: str, stage: str, trusted: bool = False, log=print
) -> list[dict]:
    """Runs every saved answer of a stage that has no wire record yet."""
    answers, path = (
        _saved(_file(folder, name, stage, "answers")),
        _file(folder, name, stage, "wire"),
    )
    have = _saved(path)
    # The ticket of an answer is the schedule's. A saved row could name another kind or another form.
    schedule = {(row["id"], row["sample"]): row for row in world.rows(stage)}
    if not set(answers) <= set(schedule):
        raise ValueError("an answer is not in the schedule")
    todo = [(key, row) for key, row in answers.items() if key not in have]

    def work(item: tuple) -> tuple:
        key, row = item
        seen = wire.observe(
            row["raw"], schedule[key]["kind"], schedule[key]["form"], trusted
        )
        return key, dict(id=row["id"], sample=row["sample"], **seen)

    with ThreadPoolExecutor(AT_ONCE) as pool, path.open("a") as out:
        for key, record in pool.map(work, todo):
            have[key] = record
            out.write(json.dumps(record, sort_keys=True) + "\n")
            out.flush()
    log(f"{name} {stage}: {len(have)} wire records")
    return list(have.values())


def scored(folder: Path, name: str, stages=("controls", "counted")) -> list[dict]:
    """Each answer of the stages with its ticket and its outcome."""
    rows = []
    for stage in stages:
        answers, records = (
            _saved(_file(folder, name, stage, "answers")),
            _saved(_file(folder, name, stage, "wire")),
        )
        for key, row in answers.items():
            if key not in records:
                raise ValueError(f"{key} has no wire record")
            rows.append(
                {
                    k: row[k]
                    for k in (
                        "id",
                        "sample",
                        "stage",
                        "kind",
                        "wording",
                        "form",
                        "reminder",
                    )
                }
                | study.outcome(records[key])
            )
    return rows


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) == 4 and argv[0] == "ask":
        return 1 if ask(Path(argv[3]), argv[1], argv[2]) else 0
    if len(argv) == 4 and argv[0] == "wire":
        run_answers(
            Path(argv[3]), argv[1], argv[2], trusted=argv[1].startswith("planted:")
        )
        return 0
    if len(argv) == 3 and argv[0] == "rule":
        print(json.dumps(study.decide(scored(Path(argv[2]), argv[1])), indent=1))
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main())
