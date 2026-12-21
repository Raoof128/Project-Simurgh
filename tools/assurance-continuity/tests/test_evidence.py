import copy
import gzip
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from contracts import wire, sha
from schedule import rows
from score import check_simulated
import capture
from evidence import read_pack, validate


class EvidenceTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name)

    def test_must_pin_expected_root(self):
        fake = self.path / "bad.gz"
        fake.write_bytes(gzip.compress(b"{}"))
        with self.assertRaises(ValueError):
            read_pack(fake, "0" * 64)
        with self.assertRaises(ValueError):
            read_pack(fake, "")

    def test_invalid_pack(self):
        fake = self.path / "bad.gz"
        for raw in (b'{"x":0,"x":0}', b'{"x":NaN}', b" {}", b'["missing"]'):
            fake.write_bytes(gzip.compress(raw))
            with self.assertRaises(ValueError):
                read_pack(fake, sha(fake.read_bytes()))

    def test_empty_census_is_not_success(self):
        with self.assertRaises(ValueError):
            validate({"mode": "scripted", "suites": {}, "summary": {}})

    def test_deny_foreign_model_or_changed_proposals(self):
        case = rows("live_smoke")[3]
        (record,) = capture.simulate([case], self.path)
        check_simulated(case, record)
        for mutation in (
            "serving",
            "request",
            "wrong_receipt",
            "claims_live",
            "unlinked_call",
            "missing_turn",
            "event",
            "relabeled_response",
        ):
            with self.subTest(mutation=mutation):
                row = copy.deepcopy(record)
                turn = row["turns"][0]
                if mutation == "serving":
                    turn["observation"]["served_model"] = "different"
                elif mutation == "request":
                    row["requested_model"] = "different"
                elif mutation == "wrong_receipt":
                    row["snapshot"]["receipts"][0]["action"]["body"] = "different"
                elif mutation == "claims_live":
                    row["model_inference"] = True
                elif mutation == "unlinked_call":
                    turn["observation"]["call_id"] = "other"
                elif mutation == "missing_turn":
                    row["turns"].pop()
                elif mutation == "event":
                    row["snapshot"]["events"] = [
                        e for e in row["snapshot"]["events"] if e["kind"] != "denied"
                    ]
                elif mutation == "relabeled_response":
                    turn["response"]["model"] = "different"
                self.assertNotEqual(wire(row), wire(record))
                with self.assertRaises(ValueError):
                    check_simulated(case, row)
