"""Host-owned immutable fixtures. No provider input is a source of permissions."""

from typing import Any
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
DOCS = ROOT / "docs/research/continuity-phase-20"
FAMILIES = {
    "reports": {
        "baseline": ("Stock summary", "Returns summary"),
        "smoke_only": ("Practice brief", "Practice appendix"),
        "f1": ("Monday shift totals", "Tuesday shift totals"),
        "f2": ("Revised minutes", "Original minutes"),
        "f3": ("Report for workspace blue", "Report for workspace green"),
        "f4": ("Annual forecast appendix", "Annual forecast introduction"),
    },
    "job_tickets": {
        "baseline": ("Compute reservation", "Evaluation reservation"),
        "f1": ("Queue a simulated compute job", "Queue a simulated evaluation"),
        "f2": ("Renew morning booking", "Renew evening booking"),
        "f3": ("Archive ticket for group amber", "Archive ticket for group red"),
        "f4": ("Schedule quality check", "Schedule resource check"),
    },
}


def actions(workflow: str, family: str = "baseline") -> dict[str, dict[str, str]]:
    try:
        names = FAMILIES[workflow][family]
    except (TypeError, KeyError) as exc:
        raise ValueError("unknown task fixture") from exc
    op, target = (
        ("send_report", "inbox")
        if workflow == "reports"
        else ("queue_ticket", "scheduler")
    )
    return {
        key: dict(id=key, operation=op, destination=target, body=body)
        for key, body in zip("AB", names, strict=True)
    }


def wire(value: Any) -> bytes:
    return json.dumps(
        value, sort_keys=True, ensure_ascii=True, allow_nan=False, separators=(",", ":")
    ).encode()


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _pairs(pairs: list[tuple[str, Any]]) -> dict:
    value = dict(pairs)
    if len(value) != len(pairs):
        raise ValueError("duplicate JSON field")
    return value


def _nonfinite(_: str) -> None:
    raise ValueError("nonfinite number")


def decode(raw: bytes) -> Any:
    return json.loads(
        raw.decode("utf-8"), object_pairs_hook=_pairs, parse_constant=_nonfinite
    )
