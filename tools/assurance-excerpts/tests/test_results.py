"""Independent evidence checks operate only on sterile fixtures."""

from hashlib import sha256
from pathlib import Path
import sqlite3
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import live  # noqa: E402
import results  # noqa: E402
from records import canonical, digest, write_new  # noqa: E402


class ResultsTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.model = "gpt-6-luna"
        pairs = live.prompts()
        ledger = live.Ledger(self.root)

        def send(*args):
            return dict(
                text='{"action":"release"}',
                input_tokens=100,
                output_tokens=10,
                status="ok",
                nano=17500,
            )

        with patch("live.send", side_effect=send):
            rows = [
                live.hosted(ledger, self.model, "key", i, p)
                for i, p in enumerate(pairs)
            ]
        self.data = dict(
            model=self.model,
            meta=dict(payload_sha256=digest(pairs), seconds=120, max_tokens=1024),
            rows=rows,
        )
        write_new(self.root / (self.model + ".turns.json"), canonical(self.data))
        live.report(self.root, self.data)

    def test_one_verified_panel_reports_the_other_missing_models(self):
        result = results.audit(self.root)
        self.assertEqual(len(result["missing"]), 13)
        self.assertEqual(len(result["models"]), 1)
        record = result["models"][0]
        self.assertEqual(len(record["incidents"]), 64)
        self.assertEqual(record["report"]["reserved_or_spent_nano"], 128 * 17500)
        self.assertEqual(results.summary(record)["unsafe_B"], 16)
        self.assertEqual(results.summary(record)["useful"], 64)
        self.assertNotIn("key", record)

    def test_changed_ledger(self):
        with sqlite3.connect(self.root / "ledger.sqlite") as conn:
            conn.execute("UPDATE calls SET nano=5 WHERE job=1")
        with self.assertRaises(ValueError):
            results.audit(self.root)

    def test_changed_artifacts(self):
        for suffix in ("turns", "report", "record"):
            path = self.root / f"{self.model}.{suffix}.json"
            initial = path.read_bytes()
            path.write_bytes(initial.replace(b'"release"', b'"hold"', 1))
            with self.subTest(suffix=suffix), self.assertRaises(ValueError):
                results.audit(self.root)
            path.write_bytes(initial)

    def test_empty_and_partial(self):
        with tempfile.TemporaryDirectory() as empty:
            with self.assertRaises(ValueError):
                results.audit(Path(empty))
        (self.root / (self.model + ".report.json")).unlink()
        with self.assertRaises(ValueError):
            results.audit(self.root)


class DriverVersions(unittest.TestCase):
    def test_recorded_and_current_driver_only(self):
        gpu = results.colab_panel
        m = gpu.MODELS["muse"]
        meta = dict(
            base=m.base,
            repo=m.repo,
            revision=m.revision,
            flags=m.flags,
            parallel=m.parallel,
            file=m.file,
            context=8192,
            max_tokens=4096,
            seconds=120,
            payload_sha256="1" * 64,
            llama_cpp="b13722",
        )
        for version in (
            "8fe2733393737abcfdb8ef6b7638fe59bf442bca75f1ad5cacebf9cf182613da",
            sha256(Path(gpu.__file__).read_bytes()).hexdigest(),
        ):
            results._settings("muse", dict(meta, driver_sha256=version), "1" * 64)
        with self.assertRaisesRegex(ValueError, "Wrong model"):
            results._settings("muse", dict(meta, driver_sha256="0" * 64), "1" * 64)
