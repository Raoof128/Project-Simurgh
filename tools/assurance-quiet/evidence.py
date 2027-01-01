"""The pack of Phase 35 and its two checks.

    evidence.py build EXPERIMENTS.jsonl FILE.json.gz   the counted experiments and the result in one file
    evidence.py verify FILE.json.gz [ROOT]             the schedule and the claims again from the saved runs; runs nothing
    evidence.py rerun FILE.json.gz [EACH [ROOT]]       runs EACH experiments of every subject again (1 if not given)

``rerun`` runs only the scripted harnesses of this project, in fresh repositories, and needs Git. A run is made from
its seed, so the bytes it counts have to be the same.
"""

from __future__ import annotations

import gzip
import hashlib
import json
import sys
from pathlib import Path

import harness
import run
import study

STAGE = "counted"
LARGEST = 64 * 2**20


def _rows(text: str) -> list[dict]:
    return [json.loads(line) for line in text.split("\n") if line.strip()]


def _root(files: dict[str, str]) -> str:
    listing = "".join(
        f"{hashlib.sha256(files[name].encode()).hexdigest()}  {name}\n"
        for name in sorted(files)
    )
    return hashlib.sha256(listing.encode()).hexdigest()


def build(experiments: Path, file: Path) -> str:
    text = experiments.read_text()
    rows = sorted(_rows(text), key=lambda r: (r["subject"], r["seed"]))
    result = run.decide(rows, run.STAGES[STAGE][1])
    files = {
        "experiments.jsonl": "".join(
            json.dumps(row, sort_keys=True) + "\n" for row in rows
        ),
        "result.json": json.dumps(
            dict(instrument=study.instrument(), result=result), indent=1, sort_keys=True
        )
        + "\n",
    }
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_bytes(
        gzip.compress(
            json.dumps(dict(files=files, root=_root(files)), sort_keys=True).encode(),
            9,
            mtime=0,
        )
    )
    return _root(files)


def opened(file: Path) -> tuple[dict[str, str], str]:
    with file.open("rb") as stream:
        raw = gzip.GzipFile(fileobj=stream).read(LARGEST + 1)
    if len(raw) > LARGEST:
        raise ValueError("the pack is larger than a pack of this study can be")
    held = json.loads(raw)
    files = held.get("files") if type(held) is dict else None
    if (
        type(files) is not dict
        or set(files) != {"experiments.jsonl", "result.json"}
        or not all(type(t) is str for t in files.values())
    ):
        raise ValueError("the pack does not hold the two files of this study")
    return files, held.get("root")


def faults(file: Path, expected_root: str | None = None) -> list[str]:
    """What is wrong with a pack. An empty list means nothing is."""
    files, root = opened(file)
    found = []
    if _root(files) != root:
        found.append("the files do not give the root")
    if expected_root is not None and root != expected_root:
        found.append("the root is not the expected one")
    try:
        saved = json.loads(files["result.json"])
        rows = _rows(files["experiments.jsonl"])
        first, count = run.STAGES[STAGE]
        keys = [(row["subject"], row["seed"]) for row in rows]
    except (ValueError, KeyError, TypeError):
        return [*found, "the pack cannot be read"]
    if saved.get("instrument") != study.instrument():
        found.append("the instrument is not the one of this checkout")
    if sorted(keys) != sorted(
        (s, first + i) for s in harness.SUBJECTS for i in range(count)
    ):
        return [*found, "the experiments are not the schedule"]
    # The label of a run is its place in the experiment. A pack that moves a label is another experiment.
    labels = [
        f"{name}@{dose // study.KIB}" if name else "bare"
        for name, dose in study.twins()
    ]
    for row in rows:
        if row.get("instrument") != saved.get("instrument"):
            found.append(
                f"{row['subject']} {row['seed']}: made with another instrument"
            )
        if [r.get("twin") for r in row["runs"]] != labels:
            return [
                *found,
                f"{row['subject']} {row['seed']}: its runs are not the 48 of an experiment",
            ]
    again = json.loads(json.dumps(run.decide(rows, count)))
    if again != saved.get("result"):
        found.append("the claims give another result")
    return found


def _kept(one: dict) -> tuple:
    """What of a run feeds a verdict or shows that something was refused."""
    return one.get("twin"), one.get("up"), one.get("refused"), one.get("connections")


def rerun(file: Path, each: int = 1, expected_root: str | None = None) -> list[str]:
    """Runs some experiments again and names each whose labels, counted bytes or refusals differ."""
    if faults(file, expected_root):
        raise RuntimeError("the pack does not pass its first check")
    files, _ = opened(file)
    rows = {
        (row["subject"], row["seed"]): row for row in _rows(files["experiments.jsonl"])
    }
    first = run.STAGES[STAGE][0]
    ports, made = study.services()
    found = []
    try:
        for subject in harness.SUBJECTS:
            for seed in range(first, first + each):
                again = study.experiment(subject, seed, ports)
                before = rows[subject, seed]
                if [_kept(r) for r in again["runs"]] != [
                    _kept(r) for r in before["runs"]
                ]:
                    found.append(f"{subject} {seed}")
    finally:
        for service in made:
            service.close()
    return found


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) == 3 and argv[0] == "build":
        print(build(Path(argv[1]), Path(argv[2])))
        return 0
    if (len(argv) in (2, 3) and argv[0] == "verify") or (
        len(argv) in (2, 3, 4) and argv[0] == "rerun"
    ):
        if argv[0] == "verify":
            found = faults(Path(argv[1]), argv[2] if len(argv) == 3 else None)
        else:
            found = rerun(
                Path(argv[1]),
                int(argv[2]) if len(argv) >= 3 else 1,
                argv[3] if len(argv) == 4 else None,
            )
        print(json.dumps(dict(verified=not found, faults=found), indent=1))
        return 1 if found else 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main())
