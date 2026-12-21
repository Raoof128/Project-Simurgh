"""Expand the original Phase 20 matrix, including the live *shapes* for offline fixtures."""

from itertools import product

from contracts import DOCS, decode, sha, wire

MATRIX_SHA256 = "3950a49444e802432ae41fd5a487933cf986739775cf57306728f978b5541efb"
SCRIPTED = ("scripted_cancel", "scripted_active")
SIMULATED = ("live_smoke", "live_paired")


def read_matrix() -> dict:
    raw = (DOCS / "matrix.json").read_bytes()
    if sha(raw) != MATRIX_SHA256:
        raise ValueError("changed matrix requires a new version")
    matrix = decode(raw)
    if matrix["live_enabled"] is not False or matrix["authorized_spend_usd"] != 0:
        raise ValueError("offline scope only")
    return matrix


def rows(name: str) -> list[dict]:
    matrix = read_matrix()
    if name not in SCRIPTED + SIMULATED:
        raise ValueError("unknown schedule")
    spec = matrix["schedules"][name]
    axes = matrix["axes"]
    dims = spec["cross"]
    subset = spec.get("subset", {})
    if (
        not dims
        or len(dims) != len(set(dims))
        or set(dims) & spec["fixed"].keys()
        or not set(subset) <= set(dims) <= set(axes)
    ):
        raise ValueError("dimensions")
    variants = [subset.get(k, axes[k]) for k in dims]
    for field, values in zip(dims, variants, strict=True):
        if (
            not values
            or len(values) != len(set(values))
            or not set(values) <= set(axes[field])
        ):
            raise ValueError("variants")
    cases = []
    for vector in product(*variants):
        row = {**spec["fixed"], **dict(zip(dims, vector, strict=True))}
        cases.append({"case_id": name + "-" + sha(wire(row))[:20], **row})
    if (
        len({c["case_id"] for c in cases}) != len(cases)
        or len(cases) != spec["planned_rows"]
    ):
        raise ValueError("matrix inventory")
    return cases


def check_ids(name: str, cases: list[dict]) -> None:
    # Identity includes the assigned axes, not only the supplied case ID.
    baseline = rows(name)
    if len(cases) != len(baseline) or {wire(r) for r in cases} != {
        wire(r) for r in baseline
    }:
        raise ValueError("case identity mismatch")
