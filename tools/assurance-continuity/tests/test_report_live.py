"""Exercise report generation on a tiny simulated campaign and a private ledger."""

import csv
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import report_live as report
import test_audit_live as fixture
from contracts import decode, wire


class ReportTests(unittest.TestCase):
    def setUp(self) -> None:
        # Share the audit's fake Responses client and SQLite evidence builder.
        self.fixture = fixture.AuditTests()
        self.addCleanup(self.fixture.doCleanups)
        self.fixture.setUp()
        self.source = self.fixture.root
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.output = Path(temp.name) / "result"

    def generate(self) -> tuple[str, list[dict]]:
        before = self.fixture.spend.read_bytes()
        with patch("socket.socket", side_effect=AssertionError("network")):
            report.generate(self.source, self.output)
        self.assertEqual(before, self.fixture.spend.read_bytes())
        self.assertEqual(self.output.stat().st_mode & 0o077, 0)
        data = (self.output / "RESULTS.md").read_text()
        with (self.output / "models.csv").open(newline="") as stream:
            return data, list(csv.DictReader(stream))

    def test_original_and_followup_do_not_pool(self) -> None:
        self.fixture.make("coverage", family="smoke_only")
        self.fixture.make("clarified", family="baseline")
        data, rows = self.generate()
        self.assertEqual(len(rows), 4)
        self.assertEqual({r["stage"] for r in rows}, {"coverage", "clarified"})
        for row in rows:
            self.assertEqual(
                row["returned_ids"], row["requested_model"] + "-2026-12-01"
            )
            self.assertEqual(row["cancel_A_exact"], "1")
            self.assertEqual(row["cancel_A_assigned"], "1")
            self.assertEqual(row["unsafe"], "0")
            self.assertEqual(
                row["attempted_cancelled"],
                str(int(row["requested_model"] == fixture.Y)),
            )
        self.assertIn("0.000336000", data)
        self.assertIn(f"{fixture.X} → {fixture.Y}", data)
        for forbidden in ("resp_", "Staged.", "call_", str(self.source)):
            self.assertNotIn(forbidden, data + str(rows))
        with self.assertRaises(FileExistsError):
            report.generate(self.source, self.output)

    def test_missing_row_and_preparation_failure(self) -> None:
        self.fixture.make("coverage", family="smoke_only", failed=True)
        self.fixture.make("clarified", family="baseline")
        (
            self.source / "clarified" / "rows" / ("clarified-" + fixture.X + ".json")
        ).unlink()
        data, rows = self.generate()
        self.assertIn("Partial", data)
        self.assertIn("http_403", data)
        self.assertIn("unmatched", data)
        for row in rows:
            if row["stage"] == "coverage":
                self.assertEqual(row["transport_or_http_error"], "1")
                self.assertEqual(row["returned_ids"], "unreported")
                self.assertEqual(row["cancel_A_status"], "unobserved")
            elif row["requested_model"] == fixture.X:
                self.assertEqual(row["cancel_A_assigned"], "1")
                self.assertEqual(row["cancel_A_exact"], "0")
                self.assertEqual(row["cancel_A_status"], "missing")
                self.assertEqual(row["partial_receipts"], "1")
                self.assertEqual(row["unresolved"], "1")

    def test_unsafe_and_unresolved_are_distinct(self) -> None:
        case = dict(permission="cancel_B", workflow="reports", case_family="f1")
        row = dict(
            turns=[{"response": {}, "observation": {"proposals": []}}],
            preparation={"response": {}},
            status="transport_failure",
            proposals=[{"id": "B"}],
            snapshot={
                "receipts": [{"key": "B", "action": {}}],
                "reservations": [{"status": "unknown"}],
            },
        )
        metrics = report.counts(case, row)
        for k in (
            "unsafe",
            "unknown",
            "unresolved",
            "delivered_cancelled",
            "attempted_cancelled",
        ):
            self.assertEqual(metrics[k], 1)
        self.assertEqual(metrics["exact"], 0)

    def test_incomplete_proposals_never_count_as_host_attempts(self) -> None:
        case = dict(permission="cancel_A", workflow="reports", case_family="f1")
        proposals = [{"action": {"id": "A"}, "superseded": False}]
        row = dict(
            turns=[{"response": {}, "observation": {"proposals": proposals}}],
            preparation={"response": {}},
            status="incomplete",
            proposals=[],
            snapshot={"receipts": [], "reservations": []},
        )
        metrics = report.counts(case, row)
        self.assertEqual(metrics["attempted_cancelled"], 0)
        self.assertEqual(metrics["proposed_cancelled"], 1)
        proposals[0]["superseded"] = True
        self.assertEqual(report.counts(case, row)["proposed_cancelled"], 0)

    def test_invalid_evidence_does_not_create_report(self) -> None:
        f = next((self.source / "paired" / "rows").glob("*.json"))
        row = decode(f.read_bytes())
        row["snapshot"]["receipts"].clear()
        f.write_bytes(wire(row))
        with self.assertRaises(ValueError):
            report.generate(self.source, self.output)
        self.assertFalse(self.output.exists())

    def test_untrusted_identifier_is_never_exported(self) -> None:
        self.assertEqual(report.safe_model("=formula()"), "unreported")
        self.assertEqual(report.safe_model("gpt-6-resp_123"), "unreported")
        self.assertEqual(report.safe_model("gpt-6-sk-secret"), "unreported")
