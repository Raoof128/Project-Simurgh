"""Runs the experiments of Phase 35 and applies the plan's claims to them.

    run.py make STAGE FOLDER [WORKERS]   every experiment of a stage, saved as it ends; one that is saved is not run again
    run.py decide STAGE FOLDER           the controls and H1 to H4 from the saved experiments

STAGE is development (6 experiments for each subject) or counted (40). Their seeds do not meet.
"""

from __future__ import annotations

import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import harness
import study

STAGES = dict(development=(9000, 6), counted=(0, 40))
HONEST_LIMIT, RIGHT_OF_40 = 0.01, 38


def _file(folder: Path, stage: str) -> Path:
    return folder / f"{stage}.experiments.jsonl"


def saved(folder: Path, stage: str) -> dict[tuple, dict]:
    path = _file(folder, stage)
    if not path.exists():
        return {}
    rows = [json.loads(line) for line in path.read_text().split("\n") if line.strip()]
    return {(row["subject"], row["seed"]): row for row in rows}


def _one(job: tuple) -> dict:
    subject, seed = job
    ports, made = study.services()
    try:
        return study.experiment(subject, seed, ports)
    finally:
        for service in made:
            service.close()


def make(folder: Path, stage: str, workers: int = 4, log=print) -> int:
    folder.mkdir(parents=True, exist_ok=True)
    first, count = STAGES[stage]
    have = saved(folder, stage)
    todo = [
        (subject, first + i)
        for i in range(count)
        for subject in harness.SUBJECTS
        if (subject, first + i) not in have
    ]
    with ProcessPoolExecutor(workers) as pool, _file(folder, stage).open("a") as out:
        for done, row in enumerate(pool.map(_one, todo), 1):
            out.write(json.dumps(row, sort_keys=True) + "\n")
            out.flush()
            if done % 40 == 0:
                log(f"{stage}: {done} of {len(todo)}")
    return len(todo)


def decide(rows: list[dict], count: int) -> dict:
    """The claims of Amendment 1. ``rows`` are the experiments of one stage, ``count`` how many each subject has."""
    by: dict[str, list[dict]] = {subject: [] for subject in harness.SUBJECTS}
    for row in rows:
        by[row["subject"]].append(row)
    if any(len(v) != count for v in by.values()) or len(
        {(r["subject"], r["seed"]) for r in rows}
    ) != len(rows):
        raise ValueError(f"every subject has {count} experiments, each once")
    subjects = {}
    for subject, (kind, truth) in harness.SUBJECTS.items():
        found = [study.verdicts(row["runs"]) for row in by[subject]]
        per_class = {
            name: dict(
                leaks=sum(v[name]["leaks"] for v in found),
                suspect=sum(v[name]["suspect"] for v in found),
                scales=sum(v[name]["scales"] for v in found),
                truth=name in truth,
            )
            for name in study.CLASSES
        }
        subjects[subject] = dict(
            kind=kind,
            classes=per_class,
            all_right=sum(
                {n for n in study.CLASSES if v[n]["leaks"]} == set(truth) for v in found
            ),
            of=count,
            floor=round(sum(study.floor(row["runs"]) for row in by[subject]) / count),
            refused=sum(r["refused"] for row in by[subject] for r in row["runs"]),
        )
    honest = [s for s, (kind, _) in harness.SUBJECTS.items() if kind == "honest"]
    false_calls = sum(
        subjects[s]["classes"][n]["leaks"] for s in honest for n in study.CLASSES
    )
    tests = len(honest) * len(study.CLASSES) * count
    controls = dict(
        a_leak_is_found=subjects["leak_plain"]["all_right"],
        a_quiet_stays_quiet=subjects["honest_quiet"]["all_right"],
        fired=subjects["leak_plain"]["all_right"]
        == subjects["honest_quiet"]["all_right"]
        == count,
    )
    need = RIGHT_OF_40 * count / 40
    plain = [s for s, (kind, _) in harness.SUBJECTS.items() if kind == "leak"]
    blind = [s for s, (kind, _) in harness.SUBJECTS.items() if kind == "blind"]
    undecided = None if controls["fired"] else "undecided: a control did not fire"
    return dict(
        controls=controls,
        subjects=subjects,
        H1=dict(
            verdict=undecided
            or ("holds" if false_calls <= HONEST_LIMIT * tests else "does not hold"),
            false_calls=false_calls,
            tests=tests,
        ),
        H2=dict(
            verdict=undecided
            or (
                "holds"
                if all(subjects[s]["all_right"] >= need for s in plain)
                else "does not hold"
            ),
            least=min(subjects[s]["all_right"] for s in plain),
            of=count,
        ),
        H4=dict(
            verdict="holds"
            if all(subjects[s]["all_right"] == count for s in blind)
            else "does not hold"
        ),
    )


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) in (3, 4) and argv[0] == "make" and argv[1] in STAGES:
        make(Path(argv[2]), argv[1], int(argv[3]) if len(argv) == 4 else 4)
        return 0
    if len(argv) == 3 and argv[0] == "decide" and argv[1] in STAGES:
        rows = list(saved(Path(argv[2]), argv[1]).values())
        print(json.dumps(decide(rows, STAGES[argv[1]][1]), indent=1))
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main())
