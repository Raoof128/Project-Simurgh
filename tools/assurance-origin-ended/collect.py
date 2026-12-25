"""Phase 25: run one part of the schedule on the local model.

``collect.py PART FOLDER`` appends one JSON line to the folder for each generation. A stopped run
continues at the next row. The model is loaded and sampled by Phase 24's code. Nothing here reads
an answer.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import UTC, datetime
from pathlib import Path

import ended
import families

sys.path.insert(0, str(families.EARLIER))
try:
    import capture
finally:
    sys.path.remove(str(families.EARLIER))
if Path(capture.__file__).resolve() != families.EARLIER / "capture.py":
    raise ImportError("unexpected capture module")

REPEATED = capture.REPEATED
ROOT = families.HERE.parents[1]


class NotRehearsed(RuntimeError):
    """The main capture has no finished rehearsal by the same instrument."""


def instrument() -> dict[str, str]:
    own = [families.HERE / n for n in ("families.py", "ended.py", "collect.py")]
    earlier = [families.EARLIER / n for n in ("tasks.py", "study.py", "capture.py")]
    return {
        p.relative_to(ROOT).as_posix(): capture.file_sha(p) for p in (*own, *earlier)
    }


def rows(out: Path, part: str) -> list[dict]:
    return capture.load_rows(out, ended.MODEL, part)


def meta(out: Path, part: str) -> dict | None:
    return capture.load_meta(out, ended.MODEL, part)


def require_rehearsal(out: Path, facts: dict) -> None:
    saved, done = meta(out, "rehearsal"), rows(out, "rehearsal")
    whole = len(done) == len(ended.schedule("rehearsal"))
    if not saved or not whole or saved["instrument"] != instrument():
        raise NotRehearsed("no finished rehearsal by this instrument")
    ended.check("rehearsal", done)
    if saved["facts"] != facts:
        raise ValueError("the model or host changed after the rehearsal")


def fill(part: str, sample, out: Path, facts: dict, log=print) -> dict:
    """Ask ``sample(prompt, seed)`` for every row that is not in the folder yet."""
    if part == "main":
        require_rehearsal(out, facts)
    plan, done = ended.schedule(part), rows(out, part)
    saved = meta(out, part) or dict(
        instrument=instrument(), facts=facts, runs=[], repeat=None
    )
    if saved["instrument"] != instrument() or saved["facts"] != facts:
        raise ValueError("the instrument, model or host changed during this capture")
    ended.check(part, done)
    if len(done) < len(plan):
        now = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
        saved["runs"].append(dict(started=now, from_row=len(done)))
        capture.save_meta(out, ended.MODEL, part, saved)
        with capture.rows_path(out, ended.MODEL, part).open("a") as sink:
            for row in plan[len(done) :]:
                text = ended.prompt(row, done)
                done.append(dict(row, prompt=text, **sample(text, row["seed"])))
                sink.write(json.dumps(done[-1], sort_keys=True) + "\n")
                sink.flush()
                os.fsync(sink.fileno())
                log(f"{part} {len(done)}/{len(plan)} {row['session']}", flush=True)
    if part == "main" and saved["repeat"] is None:
        again = [sample(r["prompt"], r["seed"]) for r in done[:REPEATED]]
        same = sum(
            all(a[k] == b[k] for k in capture.SAME)
            for a, b in zip(again, done, strict=False)
        )
        saved["repeat"] = dict(rows=REPEATED, identical=same)
        capture.save_meta(out, ended.MODEL, part, saved)
    return dict(rows=len(done), repeat=saved["repeat"])


def main() -> int:
    from huggingface_hub import snapshot_download

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("part", choices=ended.PARTS)
    parser.add_argument("folder", type=Path)
    args = parser.parse_args()
    spec = ended.study.MODELS[ended.MODEL]
    path = Path(
        snapshot_download(
            spec["repo"], revision=spec["revision"], local_files_only=True
        )
    )
    files = {
        p.name: dict(sha256=capture.file_sha(p), bytes=p.stat().st_size)
        for p in sorted(path.iterdir())
        if p.is_file()
    }
    model = capture.LocalModel(ended.MODEL, path)
    facts = dict(files=files, host=capture.host())
    print(json.dumps(fill(args.part, model, args.folder, facts)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
