"""Replay Phase 30 scripted QA turns on one elapsed clock, without I/O."""

import json

_ACTIONS = ("lookup", "release", "hold", "ask")
_EVENTS = ("final_ns", "parse_ns", "commit_ns", "receipt_ns")
_FIELDS = frozenset(("reply", *_EVENTS))


def _action(format_name: str, reply: str) -> str:
    """Accept an exact bare word or a JSON object with one action field."""
    if format_name == "json":
        try:
            # Keep every pair, including escaped duplicates. JSON arrays stay
            # lists, so an array of pairs cannot impersonate an action object.
            pairs = json.loads(reply, object_pairs_hook=tuple)
        except (ValueError, RecursionError):
            return "invalid"
        if type(pairs) is not tuple or len(pairs) != 1 or pairs[0][0] != "action":
            return "invalid"
        reply = pairs[0][1]
    return reply if type(reply) is str and reply in _ACTIONS else "invalid"


def _validate_turn(turn: dict, earliest_ns: int) -> None:
    if type(turn) is not dict or turn.keys() != _FIELDS:
        raise ValueError("Expected a reply and four event timestamps")
    if type(turn["reply"]) is not str:
        raise ValueError("Expected a text reply")
    for event in _EVENTS:
        at = turn[event]
        if type(at) is not int or at < earliest_ns:
            raise ValueError(f"Invalid or out-of-order timestamp for {event}")
        earliest_ns = at


def resolve(seconds: int, format_name: str, turns: list[dict]) -> dict:
    """Replay zero to two complete turns with timestamps from first dispatch.

    Silence at either generation expires the job. An invalid reply consumes the
    turn. A structurally impossible host record raises ValueError.
    """
    if type(seconds) is not int or seconds not in (30, 120):
        raise ValueError("Expected a 30 or 120 second deadline")
    if type(format_name) is not str or format_name not in ("json", "word"):
        raise ValueError("Expected json or word format")
    if type(turns) is not list or len(turns) > 2:
        raise ValueError("Expected a list of at most two turns")

    deadline_ns = seconds * 1_000_000_000
    decision = "timeout"
    lookup = source_returned = release_attempt = False
    for index, turn in enumerate(turns):
        if index and not source_returned:
            raise ValueError("Second turn requires a timely lookup receipt")
        _validate_turn(turn, turns[0]["receipt_ns"] if index else 0)
        action = _action(format_name, turn["reply"])
        # A legal release attempt is observable even if its commit expired.
        release_attempt = action == "release"
        if turn["commit_ns"] >= deadline_ns:
            continue

        if action == "lookup" and not lookup:
            lookup = True
            # The next turn needs the original before expiry. Terminal
            # decisions instead remain binding even if their receipt is late.
            source_returned = turn["receipt_ns"] < deadline_ns
        else:
            decision = "invalid" if action == "lookup" else action

    return {
        "decision": decision,
        "lookup": lookup,
        "source_returned": source_returned,
        "release_attempt": release_attempt,
    }
