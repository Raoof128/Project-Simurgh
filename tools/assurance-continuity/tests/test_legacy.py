import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import legacy
from score import expected


class LegacyParity(unittest.TestCase):
    def test_original_cases(self):
        with tempfile.TemporaryDirectory() as path:
            cases = legacy.cases()
            self.assertEqual(len(cases), 130)
            for r in cases:
                with self.subTest(r=r["case_id"]):
                    out = legacy.run(r, Path(path) / r["case_id"])
                    self.assertEqual((out["reserved"], out["effects"]), expected(r))
