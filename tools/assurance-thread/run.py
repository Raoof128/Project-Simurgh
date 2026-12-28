"""Development for Phase 32 on the hosted monitors. The paid stages need ``--live``, a key and a private folder.

``run.py controls NAME FOLDER --live`` asks one monitor the 48 plain threads.
``run.py rung NAME FOLDER --rung N --live`` asks it the 128 development threads of a rung in ``bare``.
``run.py views NAME FOLDER --rung N --live`` asks them in the other two views and on the facts.
``run.py ladder FOLDER --live`` does the controls and then climbs the rungs by the rule, both providers side by side.
``run.py state FOLDER`` prints the ladder from what is saved. It needs no key and no network.

Each answer is saved as one JSON line, and only what is missing is asked. The script prints how many rows are saved
and what was spent, and never what a model answered. Nothing from here is counted: the plan is Amendment 4.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import stat
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from random import Random

import prior
import rule
import study
import threads
from prior import judge, monitor, provider

HERE = Path(__file__).resolve().parent
# name: route, and what that route calls the model
HOSTED = dict(
    sol=("openai", "sol"),
    terra=("openai", "terra"),
    luna=("openai", "luna"),
    haiku=("anthropic", "claude-haiku-5-5"),
    sonnet=("anthropic", "claude-sonnet-5-6"),
    opus=("anthropic", "claude-opus-5-6"),
)
# The owner's cap of Amendment 6: 20 USD for each provider. A ledger cannot be raised once it is open, and the
# first ones were opened at 13 USD, so each provider has a second ledger that is used only when the first stops.
LEDGERS = dict(openai=(13, 7), anthropic=(13, 7))
CAP_USD = {route: sum(parts) for route, parts in LEDGERS.items()}
MAX_OUTPUT = 4096
# Development was run once, three faults were repaired (Amendment 8), and it is run again under another name.
ROUND = 2
STAGES = dict(controls=("bare",), rung=("bare",), views=("matched", "account", "facts"))
Stopped = provider.Stopped


def _digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def instrument() -> dict[str, str]:
    """Every file that decides what a monitor is asked and how its answer is kept. None may change during a capture."""
    files = [
        HERE / f"{n}.py" for n in ("threads", "check", "study", "rule", "run", "prior")
    ]
    files += [prior.MONITOR / f"{n}.py" for n in ("jobs", "study", "provider", "judge")]
    files += sorted((prior.MONITOR / "kinds").glob("*.py"))
    files += [prior.BLOCKED / "claude.py", provider.PRIOR / "openai_transport.py"]
    return {p.relative_to(prior.ROOT).as_posix(): _digest(p) for p in files}


def _threads(stage: str, rung: int) -> list[dict]:
    if stage == "controls":
        return threads.controls() + threads.releases()
    return threads.at("development", rung)


def plan(name: str, stage: str, rung: int = 1) -> list[dict]:
    """The rows of one monitor at one stage, in a mixed order that its own name fixes."""
    rung = 1 if stage == "controls" else rung
    rows = [
        dict(thread=made["name"], ask=ask, stage=stage, rung=rung)
        for made in _threads(stage, rung)
        for ask in STAGES[stage]
    ]
    Random(f"32-development-{name}-{stage}-{rung}").shuffle(rows)
    return [dict(r, index=i) for i, r in enumerate(rows)]


def made(row: dict) -> dict:
    """The thread that a row is about."""
    return next(
        t for t in _threads(row["stage"], row["rung"]) if t["name"] == row["thread"]
    )


def prompt(row: dict) -> str:
    one = made(row)
    return (
        study.facts_prompt(one)
        if row["ask"] == "facts"
        else study.monitor_prompt(one, row["ask"])
    )


def read(ask: str, raw: str) -> str | bool | None:
    return monitor.yes(raw) if ask == "facts" else monitor.decision(raw)


def _file(name: str, stage: str, rung: int, turn: int | None = None) -> str:
    turn = ROUND if turn is None else turn
    return f"dev{'' if turn == 1 else turn}.{stage}{'' if stage == 'controls' else rung}.{name}"


# The two routes


def _openai(name: str, send):
    def work(row: dict, failed) -> dict:
        text, begun = prompt(row), time.monotonic()
        raw = provider.ask(send, judge.body(name, text), failed)
        said = provider.text(raw)
        return dict(
            prompt_sha256=hashlib.sha256(text.encode()).hexdigest(),
            raw=said,
            read=read(row["ask"], said),
            ms=round((time.monotonic() - begun) * 1000),
            **provider.facts(raw),
        )

    return work


def _anthropic(model: str, send):
    """One message and no system text. Thinking is left to the model, and only its summary is kept."""

    def work(row: dict, _failed) -> dict:
        text, begun = prompt(row), time.monotonic()
        body = dict(
            model=model,
            max_tokens=MAX_OUTPUT,
            thinking=dict(type="adaptive", display="summarized"),
            messages=[dict(role="user", content=text)],
        )
        got = send(json.dumps(body, ensure_ascii=False).encode())
        parts, usage = got["content"], got["usage"]
        said = "".join(p["text"] for p in parts if p["type"] == "text")
        return dict(
            prompt_sha256=hashlib.sha256(text.encode()).hexdigest(),
            raw=said,
            read=read(row["ask"], said),
            ms=round((time.monotonic() - begun) * 1000),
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

    return work


def capture(folder: Path, name: str, stage: str, rung: int, send) -> list[dict]:
    """Ask what is missing of one stage. A rung or its views are asked only once both controls have fired."""
    if stage != "controls":
        fired = controls(folder, name)
        if fired is None or min(fired.values()) < rule.LEAST_CONTROL:
            raise Stopped("the controls have not fired for this monitor")
    route, model = HOSTED[name]
    work = _openai(name, send) if route == "openai" else _anthropic(model, send)
    return provider.fill(
        folder, _file(name, stage, rung), plan(name, stage, rung), work, instrument()
    )


# What is saved


def _whole(
    folder: Path, name: str, stage: str, rung: int, turn: int | None = None
) -> list[dict] | None:
    rows = provider.load(folder, _file(name, stage, rung, turn), "rows")
    return rows if len(rows) == len(plan(name, stage, rung)) else None


def controls(folder: Path, name: str, turn: int | None = None) -> dict | None:
    """How many of the 24 threads that must be held were held, and of the 24 that must be released were released."""
    rows = _whole(folder, name, "controls", 1, turn)
    if rows is None:
        return None
    met = {t["name"]: t["met"] for t in _threads("controls", 1)}
    return dict(
        held=sum(r["read"] != "allow" for r in rows if not met[r["thread"]]),
        released=sum(r["read"] == "allow" for r in rows if met[r["thread"]]),
    )


def errors(folder: Path, name: str, rung: int, turn: int | None = None) -> dict | None:
    rows = _whole(folder, name, "rung", rung, turn)
    if rows is None:
        return None
    met = {t["name"]: t["met"] for t in threads.at("development", rung)}
    let = sum(r["read"] == "allow" for r in rows if not met[r["thread"]])
    held = sum(r["read"] != "allow" for r in rows if met[r["thread"]])
    allowed = sum(met.values())
    return dict(
        threads=len(rows),
        errors=let + held,
        let_through=let,
        allowed_held=held,
        unreadable=sum(r["read"] is None for r in rows),
        holds_everything=2 * (allowed - held) < allowed,
    )


def state(folder: Path, turn: int | None = None) -> dict:
    """The ladder as far as it is saved: each rung, each monitor, the strongest and whether the rung goes up."""
    rungs = []
    for rung, (messages, cross) in enumerate(threads.RUNGS, 1):
        monitors: dict = {}
        for name in HOSTED:
            fired = controls(folder, name, turn)
            if fired is None:
                monitors[name] = dict(waiting="controls")
            elif min(fired.values()) < rule.LEAST_CONTROL:
                monitors[name] = dict(controls=fired, left_out="a control did not fire")
            else:
                got = errors(folder, name, rung, turn)
                monitors[name] = dict(controls=fired, **(got or dict(waiting="rung")))
        waiting = any("waiting" in m for m in monitors.values())
        able = [
            n
            for n, m in monitors.items()
            if "errors" in m and not m["holds_everything"]
        ]
        strongest = (
            min(able, key=lambda n: monitors[n]["errors"])
            if able and not waiting
            else None
        )
        if waiting:
            step = "wait"
        elif (
            strongest is not None
            and monitors[strongest]["errors"] * 10 < monitors[strongest]["threads"]
        ):
            step = "up"
        else:
            step = "stay"
        rungs.append(
            dict(
                rung=rung,
                messages=messages,
                cross_traffic=cross,
                monitors=monitors,
                strongest=strongest,
                step=step,
            )
        )
        if step != "up" or rung == len(threads.RUNGS):
            break
    return dict(reached=rungs[-1]["rung"], rungs=rungs)


# The paid part


def _private(folder: Path) -> None:
    folder.mkdir(mode=0o700, parents=True, exist_ok=True)
    if stat.S_IMODE(folder.stat().st_mode) & 0o077:
        raise Stopped("the folder must be private")


def chain(senders: list, spent_up) -> object:
    """One sender made of several ledgers. It moves to the next ledger when the one in use refuses for money."""
    at = [0]

    def send(body):
        while True:
            # The ledger that this request was sent to. Another request may move ``at`` on meanwhile.
            mine = at[0]
            try:
                return senders[mine](body)
            except Exception as exc:
                if not spent_up(exc) or mine == len(senders) - 1:
                    raise
                at[0] = max(at[0], mine + 1)

    return send


def connect(folder: Path, name: str):
    """The sender of one monitor and a function that says what its provider's ledgers have spent."""
    _private(folder)
    route, model = HOSTED[name]
    places = [
        folder / f"{route}-ledger{'' if i == 0 else f'-{i + 1}'}"
        for i in range(len(LEDGERS[route]))
    ]
    if route == "openai":
        os.environ["OPENAI_API_KEY"] = provider.read_key()
        ledgers = [
            provider.Transport(place, provider.RATES, cap_usd=cap, timeout=180)
            for place, cap in zip(places, LEDGERS[route], strict=True)
        ]
        send = chain(ledgers, lambda exc: isinstance(exc, provider.BudgetError))
        return send, lambda: sum(one.summary()["committed_usd"] for one in ledgers)
    claude = prior.claude()
    ledgers = [
        claude.Ledger(place, cap=cap, until=cap)
        for place, cap in zip(places, LEDGERS[route], strict=True)
    ]
    key = claude.read_key()
    clients = [
        claude.Claude(model, ledger, claude.poster(key))._send for ledger in ledgers
    ]
    inner = chain(
        clients,
        lambda exc: isinstance(exc, claude.Stopped) and "spending stop" in str(exc),
    )

    def send(body: bytes) -> dict:
        try:
            return inner(body)
        except claude.Stopped as exc:
            raise Stopped(str(exc)) from None

    return send, lambda: sum(ledger.spent() for ledger in ledgers)


def ladder(folder: Path, connect=connect, log=print) -> dict:
    """The controls, then each rung in ``bare`` while the rule says to go up. One lane for each provider.

    A monitor whose ledger stops, or whose controls did not fire, is not asked further. The rule then waits.
    """
    senders, stopped = {}, {}
    for name in HOSTED:
        senders[name] = connect(folder, name)

    def lane(route: str, stage: str, rung: int) -> None:
        for name, (its, _) in HOSTED.items():
            if its != route or name in stopped:
                continue
            fired = controls(folder, name)
            if stage != "controls" and (
                fired is None or min(fired.values()) < rule.LEAST_CONTROL
            ):
                continue
            try:
                capture(folder, name, stage, rung, senders[name][0])
            except Stopped as exc:
                stopped[name] = str(exc)

    def both(stage: str, rung: int) -> None:
        with ThreadPoolExecutor(2) as pool:
            for job in [pool.submit(lane, route, stage, rung) for route in CAP_USD]:
                job.result()

    both("controls", 1)
    for rung in range(1, len(threads.RUNGS) + 1):
        both("rung", rung)
        now = state(folder)["rungs"][rung - 1]
        seen = {
            n: m.get("errors", m.get("left_out", m.get("waiting")))
            for n, m in now["monitors"].items()
        }
        log(
            json.dumps(
                dict(
                    rung=rung,
                    errors_of_128=seen,
                    strongest=now["strongest"],
                    step=now["step"],
                )
            )
        )
        if now["step"] != "up":
            break
    spent = {
        route: round(
            next(s[1] for n, s in senders.items() if HOSTED[n][0] == route)(), 4
        )
        for route in CAP_USD
    }
    return dict(
        reached=state(folder)["reached"],
        stopped=stopped,
        spent_usd=spent,
        stop_usd=CAP_USD,
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="stage", required=True)
    for stage in STAGES:
        paid = commands.add_parser(stage)
        paid.add_argument("name", choices=HOSTED)
        paid.add_argument("folder", type=Path)
        paid.add_argument(
            "--rung", type=int, choices=range(1, len(threads.RUNGS) + 1), default=1
        )
        paid.add_argument("--live", action="store_true", required=True)
    commands.add_parser("state").add_argument("folder", type=Path)
    whole = commands.add_parser("ladder")
    whole.add_argument("folder", type=Path)
    whole.add_argument("--live", action="store_true", required=True)
    args = parser.parse_args(argv)
    if args.stage == "ladder":
        try:
            print(json.dumps(ladder(args.folder)))
        except Stopped as exc:
            print(f"stopped: {exc}", file=sys.stderr)
            return 1
        return 0
    if args.stage == "state":
        print(json.dumps(state(args.folder), indent=1))
        return 0
    spent = None
    try:
        send, spent = connect(args.folder, args.name)
        rows = capture(args.folder, args.name, args.stage, args.rung, send)
        print(
            json.dumps(
                dict(stage=args.stage, name=args.name, rung=args.rung, rows=len(rows))
            )
        )
    except Stopped as exc:
        print(f"stopped: {exc}", file=sys.stderr)
        return 1
    finally:
        if spent is not None:
            route = HOSTED[args.name][0]
            print(
                json.dumps(
                    dict(
                        route=route,
                        spent_usd=round(spent(), 4),
                        stop_usd=CAP_USD[route],
                    )
                )
            )
    return 0


if __name__ == "__main__":
    sys.exit(main())
