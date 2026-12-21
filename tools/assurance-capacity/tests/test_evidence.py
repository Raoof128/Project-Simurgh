"""Require the full paired experiment, including order, provenance and control losses."""

import copy
import gzip
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import replay
from predecessor import DOCS, contracts
from scoring import summarize
from study import schedule


class EvidenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        cls.path = Path(temp.name) / "pack.gz"
        cls.root = replay.capture(cls.path)["root"]
        cls.data = replay.read(cls.path, cls.root)

    def test_denominators_and_direction(self):
        cases = list(schedule())
        self.assertEqual(len(set(cases)), 112)
        self.assertEqual(sum(c.primary for c in cases), 8)
        self.assertEqual(sum(c.withdrawn is None for c in cases), 16)
        summary = self.data["summary"]
        for arm, primary, surviving, retirements in [
            ("phase20", 0, 80, 0),
            ("phase21", 8, 88, 16),
        ]:
            self.assertEqual(
                summary[arm],
                dict(
                    primary=primary,
                    surviving_deliveries=surviving,
                    retirements=retirements,
                    irrevocable_deliveries=16,
                    releases_after_withdrawal=0,
                    active_one_slot_complete=0,
                    active_two_slots_complete=8,
                ),
            )

    def test_saved_indexes_match_the_evidence(self):
        folder = DOCS / "offline-v1"
        root = (folder / "ROOT.sha256").read_text(encoding="ascii").strip()
        saved = replay.read(folder / "evidence.json.gz", root)
        for name, key in (("inputs", "sources"), ("summary", "summary")):
            index = contracts.decode((folder / f"{name}.json").read_bytes())
            self.assertEqual(contracts.wire(index), contracts.wire(saved[key]))

    def test_missing_extra_duplicate_or_reordered_assignments(self):
        rows = self.data["rows"]
        for invalid in (
            [],
            rows[:-1],
            rows + rows[:1],
            [rows[1], *rows[1:]],
            rows[::-1],
        ):
            with self.assertRaises(ValueError):
                summarize(invalid)

    def test_mutated_trace_or_binding(self):
        for field in (
            "order",
            "decision",
            "charge",
            "receipt",
            "duplicate",
            "event",
            "type",
            "leak",
        ):
            with self.subTest(field=field):
                rows = self.data["rows"].copy()
                rows[1] = copy.deepcopy(rows[1])
                row = rows[1]
                snap = row["phase21"]["snapshot"]
                if field == "order":
                    row["case"]["order"] = "BA"
                elif field == "decision":
                    row["phase20"]["decisions"][1] = "observed"
                elif field == "charge":
                    snap["reservations"][0]["status"] = "released"
                elif field == "receipt":
                    snap["receipts"][0]["action"]["body"] = "different"
                elif field == "duplicate":
                    snap["arrivals"] *= 2
                elif field == "event":
                    snap["events"].pop(2)
                elif field == "type":
                    snap["state"]["revision"] = True
                else:
                    snap["state"]["handle"] = "dummy"
                with self.assertRaises(ValueError):
                    summarize(rows)

    def test_mismatched_root_inputs_and_summary(self):
        with self.assertRaisesRegex(ValueError, "root mismatch"):
            replay.read(self.path, "0" * 64)
        for field in ("sources", "summary", "model_inference", "schema"):
            fake = dict(self.data)
            fake[field] = True if field == "model_inference" else {}
            blob = gzip.compress(contracts.wire(fake))
            path = self.path.with_name(field)
            path.write_bytes(blob)
            with self.assertRaises(ValueError):
                replay.read(path, contracts.sha(blob))

    def test_duplicate_field_and_expansion_limits(self):
        for raw in (b'{"rows":[],"rows":[]}', b"x" * (replay.MAX_JSON + 1)):
            blob = gzip.compress(raw)
            path = self.path.with_name("invalid")
            path.write_bytes(blob)
            with self.assertRaises(ValueError):
                replay.read(path, contracts.sha(blob))

    def test_replay_must_run_and_compare(self):
        rows = self.data["rows"].copy()
        rows[7] = rows[8]
        with patch.object(replay, "execute", return_value=rows):
            with self.assertRaisesRegex(ValueError, "pair 7"):
                replay.verify(self.path, self.root)

    def test_capture_refuses_overwrite(self):
        with patch.object(replay, "execute", return_value=self.data["rows"]):
            with self.assertRaises(FileExistsError):
                replay.capture(self.path)
        self.assertEqual(contracts.sha(self.path.read_bytes()), self.root)
