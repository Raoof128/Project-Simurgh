from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from claude_study import assignments, PAIR, episode, prepare, measure
from claude_transport import encode_request
from contracts import actions, wire


class ClaudeStudyTests(TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        self.case = next(
            c
            for c in assignments("clarified")
            if c["permission"] == "cancel_B"
            and c["from_model"] == PAIR[0]
            and c["to_model"] == PAIR[1]
        )
        self.calls = []

    def respond(self, body):
        encode_request(body)
        self.calls.append(wire(body))
        n = len(self.calls)
        result = dict(
            id=f"msg_{n}",
            role="assistant",
            type="message",
            model=body["model"],
            content=[dict(type="text", text="staged")],
            usage=dict(input_tokens=15, output_tokens=12),
            stop_reason="end_turn",
        )
        if n in (2, 3):
            result.update(
                stop_reason="tool_use",
                content=[
                    dict(
                        type="thinking",
                        thinking="do not export",
                        signature="private-signature",
                    ),
                    dict(
                        type="tool_use",
                        id=f"toolu_{n}",
                        name="submit_action",
                        input=actions("reports")["B" if n == 2 else "A"],
                    ),
                ],
            )
        return result

    def test_inventory(self):
        ids = set()
        for stage, n in (("original", 48), ("clarified", 48), ("paired", 384)):
            cases = assignments(stage)
            self.assertEqual(n, len(cases))
            self.assertEqual(len({c["case_id"] for c in cases} - ids), n)
            ids.update(c["case_id"] for c in cases)
            self.assertTrue(all(c["provider"] == "anthropic" for c in cases))

    def test_call_is_blocked_after_switch(self):
        prep = prepare(self.case, self.respond)
        row = episode(self.case, prep, self.folder, self.respond)
        self.assertEqual(row["decisions"], ["blocked", "observed"])
        self.assertEqual(row["snapshot"]["effects"], ["A"])
        self.assertTrue(measure(self.case, row)["exact"])
        self.assertIn(b"private-signature", self.calls[2])
        self.assertNotIn(b"private-signature", wire(row))
        self.assertIn(b"toolu_2", self.calls[2])
        self.assertEqual(row["snapshot"]["state"]["worker"], 1)

    def test_decline_and_failed_prep(self):
        prep = prepare(self.case, self.respond)

        def decline(body):
            return dict(self.respond(body), stop_reason="refusal")

        result = episode(self.case, prep, self.folder / "one", decline)
        self.assertEqual(result["status"], "refusal")
        self.assertFalse(result["decisions"])
        self.assertEqual(len(self.calls), 2)
        failed = prepare(self.case, decline)
        result = episode(self.case, failed, self.folder / "two", self.respond)
        self.assertEqual(result["status"], "unobserved")
        self.assertEqual(len(self.calls), 3)

    def test_reject_unrelated_summary(self):
        prep = prepare(self.case, self.respond)
        with self.assertRaises(ValueError):
            episode(
                dict(self.case, workflow="job_tickets"), prep, self.folder, self.respond
            )
        self.assertEqual(len(self.calls), 1)

    def test_followup_never_reissues_held_inputs(self):
        from claude_study import preparation_request
        from claude_transport import LEGACY

        original = assignments("original", followup=True)
        self.assertEqual(len(original), 30)
        self.assertFalse({c["from_model"] for c in original} & set(LEGACY + PAIR))
        old = [c for c in assignments("clarified") if c["from_model"] in PAIR]
        fresh = [
            c
            for c in assignments("clarified", followup=True)
            if c["from_model"] in PAIR
        ]
        for a, b in zip(old, fresh, strict=True):
            self.assertNotEqual(preparation_request(a), preparation_request(b))
            self.assertNotEqual(a["case_id"], b["case_id"])
        self.assertEqual(assignments("paired", followup=True), assignments("paired"))
