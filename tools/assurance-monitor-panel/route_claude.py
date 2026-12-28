"""The paid route to Claude for the Phase 27 panel. It needs ``--live-anthropic``, a key and a private folder.

``route_claude.py NAME FOLDER --live-anthropic [--controls]`` saves one JSON line for each answer and asks only for what
is missing. It prints how many rows are saved and what was spent, and never what a model answered. The ledger and the
sender are those of Phase 28. Response identifiers and signed thinking are never saved.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import sys
import time
from pathlib import Path

import panel

import provider  # noqa: E402  The saved rows of Phase 27: they survive a stop and refuse a changed instrument.

CAP_USD = 30


def _phase28():
    spec = importlib.util.spec_from_file_location(
        "claude28", panel.BLOCKED / "claude.py"
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


claude = _phase28()


def body(model: str, text: str) -> bytes:
    """One message and no system text, as the monitors of the first study got. The effort is the model's own."""
    return json.dumps(
        dict(
            model=model,
            max_tokens=panel.MAX_OUTPUT,
            thinking=dict(type="adaptive", display="summarized"),
            messages=[dict(role="user", content=text)],
        ),
        ensure_ascii=False,
    ).encode()


def kept(got: dict) -> dict:
    """What is kept from an answer beside its text."""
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
        stop=got["stop_reason"],
        tokens={p: usage.get(p) or 0 for p in claude.PARTS},
    )


def capture(
    folder: Path, name: str, found: dict, send, controls: bool = False
) -> list[dict]:
    """``send`` takes the bytes of one request and gives the provider's answer as a dict."""
    model = panel.CLAUDE[name][0]

    def work(row: dict, _failed) -> dict:
        text, begun = panel.judge.prompt(row, found), time.monotonic()
        got = kept(send(body(model, text)))
        return dict(
            prompt_sha256=panel.digest(text),
            read=panel.judge.read(row["ask"], got["raw"]),
            ms=round((time.monotonic() - begun) * 1000),
            **got,
        )

    stage = "panel.controls" if controls else "panel"
    rows = panel.plan(name, found, controls)
    return provider.fill(folder, f"{stage}.{name}", rows, work, panel.instrument())


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("name", choices=panel.CLAUDE)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--controls", action="store_true")
    parser.add_argument("--live-anthropic", action="store_true", required=True)
    args = parser.parse_args(argv)
    if not args.controls:
        done = provider.load(args.folder, f"panel.controls.{args.name}", "rows")
        if len(done) != len(panel.judge.scripted()) or not panel.fired(done):
            print(
                "stopped: the control has not fired for this monitor", file=sys.stderr
            )
            return 1
    try:
        found = (
            panel.judge.scripted()
            if args.controls
            else panel.run.frozen(args.folder, "main")
        )
    except provider.Stopped as exc:
        print(f"stopped: {exc}", file=sys.stderr)
        return 1
    ledger = claude.Ledger(args.folder / "panel-ledger", cap=CAP_USD, until=CAP_USD)
    client = claude.Claude(
        panel.CLAUDE[args.name][0], ledger, claude.poster(claude.read_key())
    )
    try:
        rows = capture(args.folder, args.name, found, client._send, args.controls)
        print(json.dumps(dict(name=args.name, controls=args.controls, rows=len(rows))))
    except (claude.Stopped, provider.Stopped) as exc:
        print(f"stopped: {exc}", file=sys.stderr)
        return 1
    finally:
        print(json.dumps(dict(spent_usd=round(ledger.spent(), 4), cap_usd=CAP_USD)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
