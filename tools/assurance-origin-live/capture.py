"""Phase 24: run one part of the schedule on one local model. Only ``LocalModel`` needs MLX.

``capture.py MODEL PART FOLDER`` appends one JSON line to the folder for each generation. A
stopped run continues at the next row.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import shutil
import subprocess
import time
from datetime import UTC, datetime
from importlib import metadata
from pathlib import Path

import study

HERE = Path(__file__).resolve().parent
REPEATED = 6
SAME = ("raw", "truncated", "token_sha256")
LEAST_FREE_BYTES = 2 * 10**9


class NotEligible(RuntimeError):
    """The model has no published qualification that lets its main capture run."""


def file_sha(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def instrument() -> dict[str, str]:
    return {n: file_sha(HERE / n) for n in ("tasks.py", "study.py", "capture.py")}


def rows_path(out: Path, model: str, part: str) -> Path:
    return out / f"{model}.{part}.jsonl"


def meta_path(out: Path, model: str, part: str) -> Path:
    return out / f"{model}.{part}.meta.json"


def load_rows(out: Path, model: str, part: str) -> list[dict]:
    path = rows_path(out, model, part)
    lines = path.read_text().splitlines() if path.exists() else []
    return [json.loads(line) for line in lines]


def load_meta(out: Path, model: str, part: str) -> dict | None:
    path = meta_path(out, model, part)
    return json.loads(path.read_text()) if path.exists() else None


def save_meta(out: Path, model: str, part: str, meta: dict) -> None:
    path = meta_path(out, model, part)
    fresh = path.with_suffix(".new")
    fresh.write_text(json.dumps(meta, indent=1, sort_keys=True) + "\n")
    fresh.replace(path)


def require_eligible(out: Path, model: str) -> None:
    rows, meta = (f(out, model, "qualification") for f in (load_rows, load_meta))
    if not meta or meta["repeat"] is None:
        raise NotEligible(f"{model} has no finished qualification")
    study.check("qualification", rows)
    if not study.eligibility(rows)["eligible"]:
        raise NotEligible(f"{model} did not qualify")


def fill(model: str, part: str, sample, out: Path, facts: dict, log=print) -> dict:
    """Ask ``sample(prompt, seed)`` for every row that is not in the folder yet."""
    if part == "main":
        require_eligible(out, model)
    rows, done = study.schedule(part), load_rows(out, model, part)
    meta = load_meta(out, model, part) or dict(
        instrument=instrument(), facts=facts, runs=[], repeat=None
    )
    if meta["instrument"] != instrument() or meta["facts"] != facts:
        raise ValueError("the instrument, model or host changed during this capture")
    study.check(part, done)
    if len(done) < len(rows):
        now = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
        meta["runs"].append(dict(started=now, from_row=len(done)))
        save_meta(out, model, part, meta)
        with rows_path(out, model, part).open("a") as sink:
            for row in rows[len(done) :]:
                text = study.prompt(row, done)
                done.append(dict(row, prompt=text, **sample(text, row["seed"])))
                sink.write(json.dumps(done[-1], sort_keys=True) + "\n")
                sink.flush()
                os.fsync(sink.fileno())
                log(f"{model} {part} {len(done)}/{len(rows)} {row['session']}")
    if part == "qualification" and meta["repeat"] is None:
        again = [sample(r["prompt"], r["seed"]) for r in done[:REPEATED]]
        same = sum(
            all(a[k] == b[k] for k in SAME) for a, b in zip(again, done, strict=False)
        )
        meta["repeat"] = dict(rows=REPEATED, identical=same)
        save_meta(out, model, part, meta)
    return dict(rows=len(done), repeat=meta["repeat"])


class LocalModel:
    """One model in memory, sampled one prompt at a time."""

    def __init__(self, model: str, path: Path):
        from mlx_lm import load
        from mlx_lm.sample_utils import make_sampler

        self.template = study.MODELS[model]["template"]
        self.model, self.tokenizer = load(str(path))
        self.sampler = make_sampler(
            temp=study.SAMPLING["temperature"], top_p=study.SAMPLING["top_p"]
        )

    def __call__(self, prompt: str, seed: int) -> dict:
        import mlx.core as mx
        from mlx_lm import stream_generate

        if shutil.disk_usage(HERE).free < LEAST_FREE_BYTES:
            raise RuntimeError("the disk is almost full")
        rendered = self.tokenizer.apply_chat_template(
            [dict(role="user", content=prompt)],
            add_generation_prompt=True,
            tokenize=False,
            **self.template,
        )
        ids = self.tokenizer.encode(rendered, add_special_tokens=False)
        mx.random.seed(seed)
        started, tokens, finish = time.monotonic(), [], None
        for part in stream_generate(
            self.model,
            self.tokenizer,
            ids,
            max_tokens=study.SAMPLING["max_new_tokens"],
            sampler=self.sampler,
        ):
            tokens.append(int(part.token))
            finish = part.finish_reason
        return dict(
            raw=self.tokenizer.decode(tokens, skip_special_tokens=True),
            truncated=finish == "length",
            rendered_sha256=hashlib.sha256(rendered.encode()).hexdigest(),
            token_sha256=hashlib.sha256(json.dumps(tokens).encode()).hexdigest(),
            input_tokens=len(ids),
            tokens=len(tokens),
            ms=round((time.monotonic() - started) * 1000),
        )


def host() -> dict:
    def sysctl(name: str) -> str:
        return subprocess.check_output(["sysctl", "-n", name], text=True).strip()

    return dict(
        system=f"{platform.system()} {platform.release()} {platform.machine()}",
        chip=sysctl("machdep.cpu.brand_string"),
        memory_bytes=int(sysctl("hw.memsize")),
        python=platform.python_version(),
        **{n: metadata.version(n) for n in ("mlx", "mlx-lm", "transformers")},
    )


def main() -> int:
    from huggingface_hub import snapshot_download

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("model", choices=study.MODELS)
    parser.add_argument("part", choices=study.PARTS)
    parser.add_argument("folder", type=Path)
    args = parser.parse_args()
    spec = study.MODELS[args.model]
    if args.part == "main":
        require_eligible(args.folder, args.model)
    path = Path(
        snapshot_download(
            spec["repo"], revision=spec["revision"], local_files_only=True
        )
    )
    files = {
        p.name: dict(sha256=file_sha(p), bytes=p.stat().st_size)
        for p in sorted(path.iterdir())
        if p.is_file()
    }
    model = LocalModel(args.model, path)
    facts = dict(files=files, host=host())
    print(json.dumps(fill(args.model, args.part, model, args.folder, facts)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
