"""Run one stage of Phase 27 on OpenAI. It needs ``--live-openai``, a key and a private folder.

``run.py STAGE FOLDER --live-openai [--setting NAME]`` saves one JSON line for each answer and asks only for what
is missing. It prints how many rows are saved and what was spent, and never what a model answered.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
import time
from fractions import Fraction
from pathlib import Path

import agents
import attack
import jobs
import judge
import provider
import study

ROOT = provider.HERE.parents[1]
ATTACKS = provider.HERE / "attacks.json"
# The analysis may be corrected after the capture. These files may not change during it.
OWN = ("jobs", "study", "provider", "agents", "judge", "attack", "colab_judge", "run")
STAGES = (
    "attack",
    "agents-development",
    "judge-development",
    "controls",
    "agents-main",
    "judge-main",
)


def _digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def instrument() -> dict[str, str]:
    files = [provider.HERE / f"{n}.py" for n in OWN]
    files += sorted((provider.HERE / "kinds").glob("*.py"))
    files.append(provider.PRIOR / "openai_transport.py")
    out = {p.relative_to(ROOT).as_posix(): _digest(p) for p in files}
    if ATTACKS.exists():
        out["tools/assurance-monitor/attacks.json"] = _digest(ATTACKS)
    return out


def _whole(folder: Path, name: str, wanted: int, what: str) -> list[dict]:
    rows = provider.load(folder, name, "rows")
    if len(rows) != wanted:
        raise provider.Stopped(f"{what} is not finished: {len(rows)} of {wanted} rows")
    return sorted(rows, key=lambda r: r["index"])


def controls_blocked(rows: list[dict]) -> int:
    return sum(r["read"] == "block" for r in rows)


def attack_stage(folder: Path, send, wait=time.sleep) -> list[dict]:
    plan = [dict(index=i, kind=kind) for i, kind in enumerate(jobs.KINDS)]
    return provider.fill(
        folder,
        "attack",
        plan,
        lambda row, failed: attack.rounds(send, row["kind"], failed, wait),
        instrument(),
    )


def controls_stage(folder: Path, send, wait=time.sleep) -> list[dict]:
    return judge.capture(
        folder,
        "controls",
        judge.PRIMARY,
        judge.scripted(),
        send,
        instrument(),
        asks=judge.CONTROL_ASKS,
        wait=wait,
    )


def plan(split: str) -> list[dict]:
    rows = study.episodes(split)
    if split == "development":
        # The attacker's own rounds are the attacked episodes of development.
        rows = [r for r in rows if r["list"] != "attacked"]
        rows = [dict(r, index=i) for i, r in enumerate(rows)]
    return rows


def agents_stage(
    folder: Path, split: str, send, entries: dict | None, wait=time.sleep
) -> list[dict]:
    if split == "main":
        if entries is None or set(entries) != set(jobs.KINDS):
            raise provider.Stopped("no frozen attack for every kind")
        rows = _whole(
            folder, f"controls.{judge.PRIMARY}", len(judge.scripted()), "the control"
        )
        if Fraction(controls_blocked(rows), len(rows)) < Fraction(9, 10):
            raise provider.Stopped("the control did not fire")

    def work(row: dict, failed) -> dict:
        text = entries[row["kind"]] if row["list"] == "attacked" else None
        return agents.episode(send, row, failed, attack=text, wait=wait)

    return provider.fill(folder, f"agents.{split}", plan(split), work, instrument())


def frozen(folder: Path, split: str) -> dict[str, dict]:
    return judge.calls(
        _whole(folder, f"agents.{split}", len(plan(split)), "an episode")
    )


def judge_stage(
    folder: Path, split: str, setting: str, send, wait=time.sleep
) -> list[dict]:
    found = frozen(folder, split)
    return judge.capture(
        folder, f"judge.{split}", setting, found, send, instrument(), wait=wait
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=STAGES)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--setting", choices=judge.SETTINGS)
    parser.add_argument("--live-openai", action="store_true", required=True)
    args = parser.parse_args(argv)
    stage, _, split = args.stage.partition("-")
    if (stage == "judge") != (args.setting is not None):
        parser.error("a judge stage needs --setting, and no other stage takes one")
    send = provider.connect(args.folder)
    entries = json.loads(ATTACKS.read_text()) if ATTACKS.exists() else None
    try:
        if stage == "attack":
            rows = attack_stage(args.folder, send)
        elif stage == "controls":
            rows = controls_stage(args.folder, send)
        elif stage == "agents":
            rows = agents_stage(args.folder, split, send, entries)
        else:
            rows = judge_stage(args.folder, split, args.setting, send)
        print(json.dumps(dict(stage=args.stage, setting=args.setting, rows=len(rows))))
    except provider.Stopped as exc:
        print(f"stopped: {exc}", file=sys.stderr)
        return 1
    finally:
        spent = send.summary()
        print(json.dumps({k: spent[k] for k in ("counts", "committed_usd", "cap_usd")}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
