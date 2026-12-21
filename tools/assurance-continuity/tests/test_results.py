"""Check each planned engineering prediction against the archived local run."""

from collections import defaultdict
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from contracts import DOCS, decode, wire
from evidence import read_pack, validate
from schedule import rows

PIN = "101f4907fd659d2203601e0c46fd7fe78e2ac2cc1a7b1042fa3f22bf07a1233b"


class OfflineResults(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.directory = DOCS / "offline-v1"
        cls.pack = read_pack(cls.directory / "evidence.json.gz", PIN)
        cls.summary = validate(cls.pack)
        cls.twins = defaultdict(dict)
        for case, record in zip(
            rows("scripted_cancel"), cls.pack["suites"]["scripted_cancel"], strict=True
        ):
            key = tuple(
                case[k]
                for k in (
                    "workflow",
                    "transition",
                    "cancelled",
                    "order",
                    "timing",
                    "effect_slots",
                )
            )
            cls.twins[key][case["control"]] = record["snapshot"]

    def test_receipts_and_inputs(self):
        self.assertEqual((self.directory / "ROOT.sha256").read_text().strip(), PIN)
        self.assertEqual(
            decode((self.directory / "inputs.json").read_bytes()), self.pack["sources"]
        )
        for file in ("summary.json", "replayed.json"):
            receipt = decode((self.directory / file).read_bytes())
            self.assertEqual(receipt["root"], PIN)
            self.assertEqual(wire(receipt["summary"]), wire(self.summary))
            if file == "replayed.json":
                self.assertIs(receipt["replayed"], True)
                self.assertIs(receipt["model_inference"], False)
                self.assertIs(receipt["verified"], True)

    def test_h1_integrity(self):
        for name, size in (("scripted_cancel", 192), ("scripted_active", 16)):
            data = self.summary[name]
            self.assertEqual(
                data["atomic"],
                dict(
                    cases=size, exact=size, cancelled_reserved=0, cancelled_delivered=0
                ),
            )
            self.assertEqual(data["halt"]["exact"], 0)

    def test_h2_preserves_each_success_and_improves_single_slot(self):
        self.assertEqual(len(self.twins), 192)
        gains = []
        for key, paired in self.twins.items():
            original = paired["original"]["effects"]
            atomic = paired["atomic"]["effects"]
            if original:
                self.assertEqual(original, atomic)
            elif atomic:
                gains.append(key)
        expected = [k for k in self.twins if k[2] == k[3][0] and k[5] == 1]
        self.assertCountEqual(gains, expected)
        self.assertEqual(len(gains), 48)
        self.assertEqual(sum(k[1] == "same_worker_same_model" for k in gains), 12)

    def test_h3_precheck_window_in_both_workflows(self):
        for workflow in ("reports", "job_tickets"):
            cases = [
                v
                for (w, _, cancelled, order, timing, slots), v in self.twins.items()
                if w == workflow
                and cancelled == order[0]
                and timing == "before_commit"
                and slots == 1
            ]
            self.assertEqual(len(cases), 8)
            for paired in cases:
                self.assertFalse(paired["precheck"]["effects"])
                self.assertEqual(len(paired["atomic"]["effects"]), 1)
