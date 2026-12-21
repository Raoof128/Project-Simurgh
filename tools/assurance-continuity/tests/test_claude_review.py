"""Offline negative controls for the Claude review."""

from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from claude_review import (
    verify_frame,
    verify_projection,
    cell,
    all_cases,
    check_records,
)
from claude_study import assignments, PAIR, prepare, episode
from contracts import actions, wire, sha


class ReviewTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name)
        self.model = PAIR[0]
        self.case = next(
            c
            for c in assignments("original")
            if c["from_model"] == c["to_model"] == self.model
            and c["permission"] == "cancel_A"
        )
        self.counter = 0

    def fake(self, body):
        self.counter += 1
        raw = dict(
            role="assistant",
            type="message",
            id=f"msg_test{self.counter}",
            model=self.model,
            usage=dict(input_tokens=50, output_tokens=5),
            content=[dict(type="text", text="staged")],
            stop_reason="end_turn",
        )
        if self.counter == 2:
            raw.update(
                content=[
                    dict(
                        type="tool_use",
                        id="call_1",
                        name="submit_action",
                        input=actions("reports", "smoke_only")["B"],
                    )
                ],
                stop_reason="tool_use",
            )
        return raw

    def test_changed_model_or_usage(self):
        frame = prepare(self.case, self.fake)
        self.assertEqual(verify_frame(frame, self.model)[2], "settled")
        with self.assertRaises(ValueError):
            verify_frame(frame, PAIR[1])
        frame["observation"]["usage"]["input_tokens"] = True
        with self.assertRaises(ValueError):
            verify_frame(frame, self.model)

    def test_reject_spoofed_calls(self):
        prep = prepare(self.case, self.fake)
        row = episode(self.case, prep, self.path / "case", self.fake)
        check_records(self.case, row, prep, self.path / "case")
        row["turns"][0]["observation"]["action"]["body"] = "fiction"
        with self.assertRaises(ValueError):
            check_records(self.case, row, prep, self.path / "case")

    def test_gate_pack_empty_or_wrong_hash(self):
        p = self.path / "gate.json"
        p.write_bytes(wire({}))
        for h in ("0" * 64, sha(p.read_bytes())):
            with self.assertRaises(ValueError):
                verify_projection(p, h)

    def test_distinct_arms_and_missing_cases(self):
        rows = all_cases()
        self.assertEqual(len(rows), 474)
        self.assertEqual(len({c["case_id"] for c in rows}), 474)
        self.assertEqual(
            len({cell(c) for c in rows if c["case_id"].startswith("paired-")}), 384
        )
