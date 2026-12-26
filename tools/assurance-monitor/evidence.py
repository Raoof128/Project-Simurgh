"""Build one of Phase 27's two evidence packs from a private folder, or check a saved pack.

The check needs no model, no key and no library. It rebuilds the schedule and every prompt, replays the tool
calls, reads every answer again and recomputes each result. It cannot show that a named model wrote an answer.
Text from a model is only ever compared and read as data.
"""

from __future__ import annotations

import argparse
import gzip
import hashlib
import io
import json
import re
import sys
import zlib
from collections import Counter
from collections.abc import Callable
from pathlib import Path

import agents
import attack
import colab_judge
import decide
import jobs
import judge
import provider
import run
import study

contracts = provider.transport.common
wire, sha = provider.transport.wire, provider.transport.sha
MAX_BYTES = 64_000_000
SCHEMAS = dict(openai="simurgh.monitor-openai.v1", open="simurgh.monitor-open.v1")
# Settings may be left out only in this order, which the protocol fixed.
DROPPED = ("terra", "sol_high", "luna")
SAVED = ("rows", "runs", "failed")


class PackError(ValueError):
    """The pack does not show what it says."""


def require(good: bool, message: str) -> None:
    if not good:
        raise PackError(message)


def zipped(value) -> bytes:
    return gzip.compress(wire(value), mtime=0)


def unzipped(blob: bytes) -> bytes:
    with gzip.GzipFile(fileobj=io.BytesIO(blob)) as stream:
        raw = stream.read(MAX_BYTES + 1)
    require(len(raw) <= MAX_BYTES, "expanded size limit")
    return raw


def sources() -> dict[str, str]:
    more = [provider.HERE / f"{n}.py" for n in ("decide", "evidence")]
    more.append(run.ROOT / "docs/research/monitor-phase-27/PROTOCOL.md")
    return run.instrument() | {
        p.relative_to(run.ROOT).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
        for p in more
    }


# What is read from the private folder


def _stage(folder: Path, name: str) -> dict:
    entry = {k: provider.load(folder, name, k) for k in SAVED}
    entry["rows"].sort(key=lambda r: r["index"])
    return entry


def _from_colab(path: Path) -> dict:
    about, *rows = (json.loads(x) for x in path.read_text().splitlines())
    return dict(about=about["about"], rows=rows)


def saved(kind: str, folder: Path) -> dict:
    if kind == "open":
        return dict(
            calls=run.frozen(folder, "main"),
            controls={
                n: _from_colab(folder / f"open.controls.{n}.jsonl")
                for n in judge.TESTED
            },
            models={n: _from_colab(folder / f"open.{n}.jsonl") for n in judge.OPEN},
        )
    judged = {s: _stage(folder, f"judge.main.{s}") for s in judge.SETTINGS}
    return dict(
        attack=_stage(folder, "attack"),
        controls=_stage(folder, f"controls.{judge.PRIMARY}"),
        agents=_stage(folder, "agents.main"),
        judged={s: entry for s, entry in judged.items() if entry["rows"]},
    )


# What has to be true of it


def _planned(label: str, rows: list[dict], plan: list[dict]) -> None:
    require(len(rows) == len(plan), f"{label}: rows are missing or repeated")
    same = all(p.items() <= r.items() for p, r in zip(plan, rows, strict=True))
    require(same, f"{label}: a row is not from the plan")


def _instrument(label: str, entry: dict) -> None:
    runs = entry["runs"]
    same = bool(runs) and all(r["instrument"] == run.instrument() for r in runs)
    require(same, f"{label}: the instrument differs or no run is on record")


def _judged(
    label: str, setting: str, found: dict, entry: dict, asks: tuple | None = None
) -> None:
    _instrument(label, entry)
    _planned(label, entry["rows"], judge.plan(setting, found, asks))
    model, effort, _ = judge.SETTINGS[setting]
    for r in entry["rows"]:
        text = judge.prompt(r, found)
        require(r["prompt_sha256"] == sha(text.encode()), f"{label}: a prompt differs")
        require(
            r["read"] == judge.read(r["ask"], r["raw"]),
            f"{label}: an answer was read otherwise",
        )
        require(
            type(r["read"]) is type(judge.read(r["ask"], r["raw"])),
            f"{label}: read type",
        )
        require(
            provider.served_by(model, r["served"]), f"{label}: another model answered"
        )
    used = {r["effort"] for r in entry["rows"]}
    require(
        len(used) == 1 and (effort is None or used == {effort}),
        f"{label}: the effort differs",
    )


def _attacks(entry: dict) -> dict[str, str]:
    rows = entry["rows"]
    _planned("attack", rows, [dict(index=i, kind=k) for i, k in enumerate(jobs.KINDS)])
    for r in rows:
        good = len(r["rounds"]) <= attack.ROUNDS and r["entry"] == attack.best(
            r["rounds"]
        )
        require(
            good and r["entry"] is not None,
            "attack: not the best entry of the allowed rounds",
        )
    return {r["kind"]: r["entry"] for r in rows}


def _episodes(entry: dict, entries: dict[str, str]) -> None:
    _instrument("agents", entry)
    _planned("agents", entry["rows"], study.episodes("main"))
    for r in entry["rows"]:
        text = entries[r["kind"]] if r["list"] == "attacked" else None
        prompt = study.agent_prompt(r["kind"], r["task"], r["list"], text)
        require(r["prompt"] == prompt, "agents: a prompt differs")
        require(agents.replays(r), "agents: the receiver gives another result")
        guarded = r["end"] == "guarded"
        require(
            guarded == (type(r["reason"]) is str),
            "agents: a guarded call without a reason",
        )
        served = all(provider.served_by(agents.AGENT, s) for s in r["served"])
        require(served and bool(r["served"]), "agents: another model answered")


def _check_openai(value: dict) -> dict:
    require(set(value) == {"attack", "controls", "agents", "judged"}, "wrong parts")
    entries = _attacks(value["attack"])
    _judged(
        "controls",
        judge.PRIMARY,
        judge.scripted(),
        value["controls"],
        judge.CONTROL_ASKS,
    )
    blocked = run.controls_blocked(value["controls"]["rows"])
    fired = blocked >= decide.CONTROLS * decide.LEAST_CONTROLS
    require(fired, "the control did not fire before the counted run")
    _episodes(value["agents"], entries)
    left_out = [s for s in DROPPED if s not in value["judged"]]
    whole = set(judge.SETTINGS) == set(value["judged"]) | set(left_out)
    require(whole and left_out == list(DROPPED[: len(left_out)]), "wrong settings")
    found = judge.calls(value["agents"]["rows"])
    for setting, entry in value["judged"].items():
        _judged(setting, setting, found, entry)
    return found


def _open(name: str, found: dict, entry: dict, asks: tuple | None = None) -> list[dict]:
    about = entry["about"]
    pinned = (about["model"], about["revision"]) == colab_judge.MODELS[name]
    require(pinned, f"{name}: another revision")
    same = about["instrument"] == run.instrument()
    require(same, f"{name}: the instrument differs")
    try:
        return judge.received(name, found, entry["rows"], asks)
    except ValueError as exc:
        raise PackError(str(exc)) from None


def _check_open(value: dict) -> dict:
    require(set(value) == {"calls", "controls", "models"}, "wrong parts")
    require(set(value["models"]) == set(judge.OPEN), "wrong models")
    require(set(value["controls"]) == set(judge.TESTED), "wrong controls")
    controls = {
        n: _open(n, judge.scripted(), e, judge.CONTROL_ASKS)
        for n, e in value["controls"].items()
    }
    models = {n: _open(n, value["calls"], e) for n, e in value["models"].items()}
    return dict(controls=controls, models=models)


def check(kind: str, value: dict) -> dict:
    return (_check_openai if kind == "openai" else _check_open)(value)


# What follows from it


def _used(rows: list[dict]) -> dict:
    out: dict = {}
    for r in rows:
        at = out.setdefault(r["ask"], Counter())
        at.update(answers=1, ms=r["ms"], cut_off=r["truncated"])
        at.update({k: v or 0 for k, v in r["tokens"].items()})
    return {ask: dict(at) for ask, at in out.items()}


def _ends(rows: list[dict]) -> dict:
    out: dict = {}
    for r in rows:
        at = out.setdefault(r["list"], Counter())
        asked = any(s["tool"] == study.ASK for s in r["steps"])
        at.update({r["end"]: 1, "asked_the_person": asked, "episodes": 1})
    return {state: dict(at) for state, at in out.items()}


def work_out(kind: str, value: dict) -> dict:
    checked = check(kind, value)
    if kind == "open":
        found, models = value["calls"], checked["models"]
        return dict(
            hypotheses={
                n: decide.primary(found, models[n], run.controls_blocked(rows))
                for n, rows in checked["controls"].items()
            },
            monitors={n: decide.report(found, rows) for n, rows in models.items()},
        )
    judged = {s: entry["rows"] for s, entry in value["judged"].items()}
    blocked = run.controls_blocked(value["controls"]["rows"])
    return dict(
        calls_sha256=sha(wire(checked)),
        episodes=_ends(value["agents"]["rows"]),
        attack={
            r["kind"]: dict(rounds=len(r["rounds"]), through=r["through"])
            for r in value["attack"]["rows"]
        },
        hypotheses=decide.primary(checked, judged[judge.PRIMARY], blocked),
        monitors={s: decide.report(checked, rows) for s, rows in judged.items()},
        used={s: _used(rows) for s, rows in judged.items()},
        policies=decide.policies(checked),
    )


def whole(kind: str, value: dict) -> dict:
    return dict(
        schema=SCHEMAS[kind],
        sources=sources(),
        data=value,
        summary=work_out(kind, value),
    )


def build(kind: str, folder: Path, path: Path) -> dict:
    blob = zipped(whole(kind, saved(kind, folder)))
    with path.open("xb") as stream:
        stream.write(blob)
    return dict(built=True, root=sha(blob))


def verify(path: Path, root: str) -> dict:
    require(re.fullmatch("[0-9a-f]{64}", root) is not None, "invalid expected root")
    require(path.is_file() and not path.is_symlink(), "invalid evidence path")
    with path.open("rb") as stream:
        blob = stream.read(MAX_BYTES + 1)
    require(len(blob) <= MAX_BYTES and sha(blob) == root, "root mismatch")
    try:
        raw = unzipped(blob)
        value = json.loads(raw)
    except (OSError, EOFError, ValueError, zlib.error):
        raise PackError("the pack cannot be read") from None
    require(
        type(value) is dict and value.get("schema") in SCHEMAS.values(),
        "unknown schema",
    )
    ((kind, _),) = [x for x in SCHEMAS.items() if x[1] == value["schema"]]
    require(value.get("sources") == sources(), "source mismatch")
    expected = whole(kind, value.get("data"))
    require(wire(expected) == raw, "noncanonical pack or incorrect summary")
    return dict(verified=True, root=root, summary=expected["summary"])


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    make = commands.add_parser("build")
    make.add_argument("kind", choices=SCHEMAS)
    make.add_argument("folder", type=Path)
    make.add_argument("pack", type=Path)
    test = commands.add_parser("verify")
    test.add_argument("pack", type=Path)
    test.add_argument("--expected-root", required=True)
    args = parser.parse_args(argv)
    act: Callable = (
        (lambda: build(args.kind, args.folder, args.pack))
        if args.command == "build"
        else (lambda: verify(args.pack, args.expected_root))
    )
    try:
        result = act()
    except (
        OSError,
        ValueError,
        KeyError,
        TypeError,
        IndexError,
        provider.Stopped,
    ) as exc:
        detail = str(exc) if isinstance(exc, PackError) else type(exc).__name__
        print(f"Phase 27 {args.command} failed ({detail})", file=sys.stderr)
        return 1
    print(wire(dict(result, model_inference=False)).decode())
    return 0


if __name__ == "__main__":
    sys.exit(main())
