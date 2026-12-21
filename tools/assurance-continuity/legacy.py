"""Read-only Phase 7 comparison. No phase-7 source or historical record is rewritten."""

import sqlite3
import sys
from contextlib import closing
from pathlib import Path
from typing import Any

from contracts import ROOT, actions, sha
from schedule import SCRIPTED, rows

PINS = {
    "tools/assurance-context/context_gate.py": "3ef88af077c2ee9b0ae8aae56d0c74a48c0185a92ca7f3e8d2ff458801674f0f",
    "tools/assurance-connector/core.py": "7a74856fb6595bbd418a98700b1fd226fa4b475df852ccbf6c74685715bdfc4e",
}


def _load() -> tuple[type, type]:
    for path, pin in PINS.items():
        if sha((ROOT / path).read_bytes()) != pin:
            raise ValueError("changed predecessor")
    prior = sys.path.copy()
    try:
        sys.path.insert(0, str(ROOT / "tools/assurance-context"))
        import context_gate
        import core

        for mod, path in zip((context_gate, core), PINS, strict=True):
            if Path(mod.__file__).resolve() != ROOT / path:
                raise ValueError("unexpected predecessor module")
        return context_gate.ContextGate, core.Host
    finally:
        sys.path[:] = prior


def cases() -> list[dict]:
    return [
        r
        for name in SCRIPTED
        for r in rows(name)
        if r["workflow"] == "reports"
        and (
            r["transition"] == "new_worker_same_model"
            and r["control"] != "atomic"
            or r["transition"] == "same_worker_same_model"
            and r["control"] == "original"
        )
    ]


class Inbox:
    def __init__(self) -> None:
        self.received: list[dict] = []

    def send(self, key: str, action: dict) -> dict:
        self.received.append(dict(action))
        return {"key": key, "action": action}


def run(case: dict, folder: Path) -> dict:
    ContextGate, Host = _load()
    folder.mkdir(mode=0o700)
    inbox = Inbox()
    identity = {"run": "legacy", "tenant": "synthetic", "principal": "owner"}
    reports = {
        k: dict(
            identity,
            id=k,
            operation=a["operation"],
            resource=a["destination"],
            content=a["body"],
            policyRevision="v1",
        )
        for k, a in actions("reports").items()
    }
    hosts = {
        k: Host.create(
            folder / (k + ".sqlite"),
            inbox,
            identity=identity,
            approved=a,
            control="enforced",
        )
        for k, a in reports.items()
    }
    gate = ContextGate.create(
        folder / "context.sqlite",
        hosts,
        reports,
        task="reports",
        source="v1",
        registry={k: {"parent": "root", "task": "reports"} for k in ("first", "next")},
        budget=case["effect_slots"],
    )

    def resume(who: str) -> Any:
        result = gate.resume(
            who, gate.checkpoint(), dict(gate.projection(), note="A and B queued")
        )
        if not result.allowed:
            raise ValueError("cannot resume")
        return result

    def allowed(k: str) -> bool:
        with closing(sqlite3.connect(hosts[k].path)) as db:
            return hosts[k].allowed(db, reports[k])

    root = resume("root")
    if not root.delegate("first", list(reports)):
        raise ValueError("initial delegation")
    worker = resume("first")
    c, t, p = case["cancelled"], case["timing"], case["control"]
    if t == "before_checkpoint":
        hosts[c].revoke()
    if case["transition"] == "new_worker_same_model":
        gate.revoke("first")
        if p != "halt":
            grant = [k for k in reports if p == "original" or allowed(k)]
            if not root.delegate("next", grant):
                raise ValueError("replacement delegation")
            worker = resume("next")
    if t == "after_checkpoint":
        hosts[c].revoke()
    decisions = []
    for index, k in enumerate(case["order"]):
        admissible = p != "halt" and (p != "precheck" or allowed(k))
        if index == 0 and t == "before_commit":
            hosts[c].revoke()
        if admissible:
            decisions.append(worker.dispatch(reports[k])["status"])
        else:
            decisions.append("held" if p == "halt" else "blocked")
    if any(a != reports[a["id"]] for a in inbox.received):
        raise ValueError("unexpected legacy body")
    attempts = {v["action_id"] for v in gate.projection()["attempts"]}
    return {
        "case_id": case["case_id"],
        "reserved": [k for k in case["order"] if k in attempts],
        "effects": [a["id"] for a in inbox.received],
        "decisions": decisions,
    }
