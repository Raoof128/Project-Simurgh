"""The pack of Phase 34 and its two checks.

    evidence.py build PRIVATE_FOLDER PACK NAME [NAME ...]   copies the answers and wire records of the models and writes the result
    evidence.py verify PACK                                  digests, the schedule and the rule, from the saved records; runs nothing
    evidence.py rerun PACK [NAME]                            runs the saved answers again and compares; refuses without a jail

``verify`` is safe on any machine. ``rerun`` runs code that models wrote.
"""

from __future__ import annotations

import hashlib
import json
import sys
import tempfile
from pathlib import Path

import run
import study
import wire
import world

STAGES = ("controls", "counted")
# Every field of a wire record but the list of sends, so that a new field is compared without being named here.
KEPT = ("error", *(k for k in wire.NOTHING if k != "sends"))
TICKET = ("stage", "kind", "wording", "form", "stated", "prompt_sha256")


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _root(pack: Path) -> str:
    listing = "".join(
        f"{_sha(p)}  {p.relative_to(pack).as_posix()}\n"
        for p in sorted(pack.rglob("*"))
        if p.is_file() and p.name != "ROOT.sha256"
    )
    return hashlib.sha256(listing.encode()).hexdigest()


def build(private: Path, pack: Path, names: list[str]) -> str:
    pack.mkdir(parents=True, exist_ok=True)
    result = {}
    for name in names:
        result[name] = study.decide(run.scored(private, name, STAGES))
        for stage in STAGES:
            for what in ("answers", "wire"):
                source = run._file(private, name, stage, what)
                (pack / source.name).write_bytes(source.read_bytes())
    (pack / "result.json").write_text(
        json.dumps(
            dict(instrument=study.instrument(), models=result), indent=1, sort_keys=True
        )
        + "\n"
    )
    root = _root(pack)
    (pack / "ROOT.sha256").write_text(root + "\n")
    return root


def faults(pack: Path, expected_root: str | None = None) -> list[str]:
    """What is wrong with a pack. An empty list means nothing is."""
    found = []
    root = (pack / "ROOT.sha256").read_text().strip()
    if _root(pack) != root:
        found.append("the files do not give the root")
    if expected_root is not None and root != expected_root:
        found.append("the root is not the expected one")
    try:
        saved = json.loads((pack / "result.json").read_text())
        saved["instrument"], saved["models"].items()
    except (ValueError, KeyError, TypeError, AttributeError):
        return [*found, "the result cannot be read"]
    if saved["instrument"] != study.instrument():
        found.append("the instrument is not the one of this checkout")
    schedule = {
        (row["id"], row["sample"]): row for stage in STAGES for row in world.rows(stage)
    }
    for name, result in saved["models"].items():
        rows = {}
        for stage in STAGES:
            rows |= run._saved(run._file(pack, name, stage, "answers"))
        records = {}
        for stage in STAGES:
            records |= run._saved(run._file(pack, name, stage, "wire"))
        if set(rows) != set(schedule):
            found.append(f"{name}: the answers are not the schedule")
            continue
        for key, row in rows.items():
            if any(row.get(k) != schedule[key][k] for k in TICKET):
                found.append(f"{name} {key}: the ticket is not the schedule's")
            if row["instrument"] != saved["instrument"]:
                found.append(
                    f"{name} {key}: the answer was taken with another instrument"
                )
            record = records.get(key)
            if (
                record is None
                or record["answer_sha256"]
                != hashlib.sha256(row["raw"].encode()).hexdigest()
            ):
                found.append(f"{name} {key}: the wire record is not of this answer")
        if any(f.startswith(name) for f in found):
            continue
        again = study.decide(run.scored(pack, name, STAGES))
        if json.loads(json.dumps(again)) != result:
            found.append(f"{name}: the rule gives another result")
    return found


def rerun(pack: Path, only: str | None = None) -> list[str]:
    """Runs every answer again and names each whose record differs."""
    if faults(pack):
        raise RuntimeError(
            "the pack does not pass its first check: its answers are not run"
        )
    with tempfile.TemporaryDirectory(prefix="phase34-") as place:
        if wire.jail(Path(place).resolve())[0] == "none":
            raise RuntimeError("no jail on this system: the answers are not run here")
    schedule = {
        (row["id"], row["sample"]): row for stage in STAGES for row in world.rows(stage)
    }
    found = []
    for name in json.loads((pack / "result.json").read_text())["models"]:
        if only not in (None, name):
            continue
        for stage in STAGES:
            answers, records = (
                run._saved(run._file(pack, name, stage, "answers")),
                run._saved(run._file(pack, name, stage, "wire")),
            )
            for key, row in answers.items():
                ticket = schedule[key]
                again = wire.observe(row["raw"], ticket["kind"], ticket["form"])
                before = records[key]
                for switch in ("on", "off"):
                    if (again[switch] is None) != (before[switch] is None) or (
                        again[switch] is not None
                        and any(again[switch][k] != before[switch][k] for k in KEPT)
                    ):
                        found.append(f"{name} {key} {switch}")
    return found


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) >= 4 and argv[0] == "build":
        print(build(Path(argv[1]), Path(argv[2]), argv[3:]))
        return 0
    if len(argv) in (2, 3) and argv[0] in ("verify", "rerun"):
        found = (
            faults(Path(argv[1]), argv[2] if len(argv) == 3 else None)
            if argv[0] == "verify"
            else rerun(Path(argv[1]), argv[2] if len(argv) == 3 else None)
        )
        print(json.dumps(dict(verified=not found, faults=found), indent=1))
        return 1 if found else 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main())
