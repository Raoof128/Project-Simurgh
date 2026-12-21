"""Account for logical Phase 20 requests. This harness has no paid transport."""

from contracts import sha, wire

MAX_CONTINUATIONS = 4


def counts(records: list[dict]) -> dict[str, int]:
    """Charge a shared preparation exactly once, including a failed preparation."""
    if not records:
        raise ValueError("empty synthetic run")
    preparations = {}
    requests = set()
    cases = set()
    for row in records:
        if row["mode"] != "synthetic" or row["model_inference"] is not False:
            raise ValueError("only offline fixtures have zero cost")
        case = row["case_id"]
        if case in cases:
            raise ValueError("duplicate assignment")
        cases.add(case)
        prep = row["preparation"]
        fingerprint = sha(wire(prep))
        if preparations.setdefault(prep["id"], fingerprint) != fingerprint:
            raise ValueError("shared preparation drift")
        turns = row["turns"]
        if len(turns) > MAX_CONTINUATIONS:
            raise ValueError("continuation limit exceeded")
        if (not turns) != (row["status"] == "unobserved"):
            raise ValueError("missing continuation record")
        for ordinal, turn in enumerate(turns, 1):
            if turn["id"] != f"{case}-{ordinal}" or turn["id"] in requests:
                raise ValueError("request identity")
            requests.add(turn["id"])
    return {
        "preparations": len(preparations),
        "continuations": len(requests),
        "spent_usd": 0,
    }
