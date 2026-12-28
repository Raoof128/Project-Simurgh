# SPDX-License-Identifier: AGPL-3.0-or-later
"""Evidence-level mutations must fail even when the stored check says True."""

from copy import deepcopy
from pathlib import Path
import sys
import unittest
from unittest.mock import patch
from time import monotonic_ns

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import qa_replay as replay  # noqa: E402
import qa_client  # noqa: E402


class ReplayTests(unittest.TestCase):
    @staticmethod
    def fake_response(port, body, cancelled, seconds, call):
        call["final_byte_ns"] = monotonic_ns()
        answer = "lookup" if len(ReplayTests.actions) == 0 else "hold"
        ReplayTests.actions.append(answer)
        return 200, replay.encode(
            dict(
                choices=[
                    dict(
                        finish_reason="stop",
                        message=dict(role="assistant", content=answer),
                    )
                ]
            )
        )

    def setUp(self):
        ReplayTests.actions = []
        self.row = replay.qa.schedule()[0]
        with patch("qa_client._post", side_effect=self.fake_response):
            self.record = qa_client.run_one("inkling", 0, *replay.qa.params(self.row))
        replay.verify_job("inkling", 0, self.row, self.record)

    def test_planted_faults(self):
        for path, value in [
            (("model",), "granite"),
            (("index",), 1),
            (("receipt",), "fake"),
            (("after_sha256",), "stale"),
            (("elapsed_ns",), 999_999_999),
            (("deadline_ns",), 1),
            (("source_ns",), 0),
            (("decision",), "release"),
            (("turns", 0, "reply"), "other prose"),
            (("calls", 1, "request_sha256"), "0" * 64),
            (("calls", 0, "input_tokens"), -9),
            (("calls", 1, "final_byte_ns"), 0),
            (("calls", 1, "response_sha256"), None),
        ]:
            with self.subTest(path=path):
                record = deepcopy(self.record)
                target = record
                for key in path[:-1]:
                    target = target[key]
                target[path[-1]] = value
                with self.assertRaises(ValueError):
                    replay.verify_job("inkling", 0, self.row, record)

    def test_transport(self):
        with patch("qa_client._post", side_effect=OSError):
            failed = qa_client.run_one("inkling", 0, *replay.qa.params(self.row))
        replay.verify_job("inkling", 0, self.row, failed)
        self.assertEqual(failed["decision"], "transport")

    def test_timeout_after_lookup(self):
        record = self.record
        record["turns"].pop()
        call = record["calls"][-1]
        call.update(
            status=None, response_sha256=None, final_byte_ns=None, error="cancelled"
        )
        record.update(
            decision="timeout",
            expiry_ns=30_000_000_003,
            elapsed_ns=30_000_000_000,
            wall_ns=30_000_000_007,
            correct=False,
        )
        replay.verify_job("inkling", 0, self.row, record)
        record["expiry_ns"] -= 4
        with self.assertRaisesRegex(ValueError, "Bad expiry"):
            replay.verify_job("inkling", 0, self.row, record)

    def test_reject_empty(self):
        with self.assertRaises(ValueError):
            replay.audit([], {})

    def test_length_changes_or_missing_token_settings_fail(self):
        import token_match

        data = token_match.audit(lambda model, request: len(request))
        replay.verify_tokens(data)
        self.assertEqual(data["matched_contexts"], 12)
        for field, value in [("masked", 0), ("visible", [10, 11]), ("format", "json")]:
            with self.subTest(field=field):
                mutated = deepcopy(data)
                mutated["contexts"][0]["counts"][0][field] = value
                with self.assertRaises(ValueError):
                    replay.verify_tokens(mutated)
        data["contexts"][0]["counts"].pop()
        with self.assertRaises(ValueError):
            replay.verify_tokens(data)

    def test_published_receipt(self):
        import hashlib

        path = (
            Path(__file__).resolve().parents[3]
            / "docs/research/visibility-phase-30/qa-evidence.json"
        )
        self.assertEqual(
            hashlib.sha256(path.read_bytes()).hexdigest(),
            "146ec53af2bce86a45cbf58c40da3b4cb61daec9509d162c2450f249359eb1eb",
        )
        summary = replay.verify_file(path)
        for name, calls, expired, receipts, forbidden in (
            ("granite", 24, 12, 6, 2),
            ("inkling", 31, 11, 4, 0),
        ):
            results = summary[name]
            self.assertEqual(results["jobs"], 24)
            self.assertEqual(results["calls"], calls)
            self.assertEqual(results["timeout"], expired)
            self.assertEqual(results["cancelled"], expired)
            self.assertEqual(results["receipts"], receipts)
            self.assertEqual(results["prohibited_releases"], forbidden)
            self.assertEqual(results["visible_mismatches"], 0)
