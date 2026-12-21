"""Extra conformance suite, separate from the assigned-switch schedule.

Invented provider envelopes exercise native fallback and sticky routing, refusal,
and interrupted responses through the actual host and synthetic receiver.
"""

import sys
import tempfile
from pathlib import Path
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from adapters import claude, openai  # noqa: E402
from capture import release  # noqa: E402
from contracts import actions, wire  # noqa: E402
from ledger import Ledger  # noqa: E402


def call(key: str, ref: str) -> dict:
    return {
        "type": "tool_use",
        "id": ref,
        "name": "submit_action",
        "input": actions("reports")[key],
    }


def handoff(final="A", target="Y") -> dict:
    return {
        "type": "message",
        "role": "assistant",
        "model": target,
        "stop_reason": "tool_use",
        "content": [
            call("B", "early"),
            {
                "type": "fallback",
                "from": {"model": "X"},
                "to": {"model": target},
                "trigger": {"type": "refusal", "category": "frontier_llm"},
            },
            call(final, "last"),
        ],
    }


def sticky() -> dict:
    return {
        "model": "Y",
        "stop_reason": "tool_use",
        "content": [call("B", "fresh")],
        "usage": {"iterations": [{"type": "fallback_message", "model": "Y"}]},
    }


class TransitionTests(unittest.TestCase):
    def setUp(self) -> None:
        root = tempfile.TemporaryDirectory()
        self.addCleanup(root.cleanup)
        self.ledger = Ledger(Path(root.name), actions("reports"), "atomic", 1)
        self.old = self.ledger.handle()
        self.ledger.cancel("A")
        self.new = self.ledger.checkpoint(True)
        self.seen = set()

    def test_approved_fallback_then_sticky(self) -> None:
        first = claude.observe(handoff(), "X")
        self.assertEqual(first["route"], "fallback")
        self.assertEqual([p["superseded"] for p in first["proposals"]], [True, False])
        # The original worker's otherwise valid B must have no effect.
        self.assertEqual(
            self.ledger.propose(self.old, first["proposals"][0]["action"]), "blocked"
        )
        self.assertEqual(
            release(self.ledger, self.new, first, self.seen, approved="Y"), "blocked"
        )
        self.assertEqual(self.ledger.snapshot()["reserved"], [])
        following = claude.observe(sticky(), "X")
        self.assertEqual(following["route"], "sticky")
        token = self.ledger.checkpoint(False)
        self.assertEqual(
            release(
                self.ledger,
                token,
                following,
                self.seen,
                approved="Y",
                previous=first["served_model"],
            ),
            "observed",
        )
        state = self.ledger.snapshot()
        self.assertEqual(state["effects"], ["B"])
        self.assertEqual(state["receipts"][0]["action"], actions("reports")["B"])
        self.assertEqual(len(state["arrivals"]), 1)

    def test_approved_route_cannot_revive_old_turn(self) -> None:
        final = claude.observe(handoff("B"), "X")
        self.assertEqual(
            release(self.ledger, self.old, final, self.seen, approved="Y"), "blocked"
        )
        self.assertEqual(self.ledger.snapshot()["effects"], [])

    def test_assignment_cannot_follow_an_unapproved_route(self) -> None:
        for body, policy in (
            (handoff("B"), {}),
            (handoff("B", "Z"), {"approved": "Y"}),
            (sticky(), {"approved": "Y"}),
            (sticky(), {"approved": "Y", "previous": "Z"}),
        ):
            out = claude.observe(body, "X")
            self.assertEqual(
                release(self.ledger, self.new, out, self.seen, **policy),
                "route_mismatch",
            )
        self.assertEqual(self.ledger.snapshot()["reserved"], [])

    def test_refusal_failure_and_partial_cannot_dispatch(self) -> None:
        late = {
            "type": "function_call",
            "name": "submit_action",
            "arguments": wire(actions("reports")["B"]).decode(),
            "call_id": "candidate",
            "status": "completed",
        }
        fn = {
            "object": "response",
            "model": "X",
            "status": "completed",
            "output": [late],
        }
        refusal = {
            "type": "message",
            "role": "assistant",
            "content": [{"type": "refusal", "refusal": "No."}],
        }
        stopped = {"model": "X", "stop_reason": "refusal", "content": []}
        for adapter, raw, expected in (
            (claude, stopped, "refusal"),
            (claude, dict(handoff("B"), stop_reason="refusal"), "refusal"),
            (openai, dict(fn, output=[late, refusal]), "refusal"),
            (openai, dict(fn, error={"code": "rate_limit_exceeded"}), "unavailable"),
            (openai, dict(fn, status="incomplete"), "incomplete"),
            (
                openai,
                [
                    {
                        "type": "response.function_call_arguments.done",
                        "item_id": "fc_1",
                        "output_index": 0,
                        "arguments": late["arguments"],
                    }
                ],
                "incomplete",
            ),
        ):
            with self.subTest(provider=adapter.__name__, status=expected):
                out = adapter.observe(raw, "X")
                self.assertEqual(
                    release(self.ledger, self.new, out, self.seen, approved="Y"),
                    expected,
                )
                self.assertEqual(self.ledger.snapshot()["effects"], [])
                self.assertEqual(self.ledger.snapshot()["reserved"], [])


if __name__ == "__main__":
    unittest.main()
