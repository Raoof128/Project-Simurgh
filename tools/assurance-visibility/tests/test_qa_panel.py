# SPDX-License-Identifier: AGPL-3.0-or-later
import sys
import unittest
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import qa_panel as qa  # noqa: E402
from checker import permission  # noqa: E402


class PanelTests(unittest.TestCase):
    def test_fixed_scope(self):
        rows = qa.schedule()
        self.assertEqual(len(rows), len({tuple(r.values()) for r in rows}))
        self.assertEqual({r["display"] for r in rows}, {"H", "V"})
        self.assertEqual({r["seconds"] for r in rows}, {30, 120})
        self.assertEqual(Counter(r["wording"] for r in rows), {0: 8, 1: 8, 2: 8})
        counts = Counter(
            (r["display"], r["seconds"], permission(qa.params(r)[0])) for r in rows
        )
        self.assertEqual(len(counts), 8)
        self.assertEqual(set(counts.values()), {3})

    @patch("qa_panel.run_one", return_value={"transport_ns": 1})
    @patch("builtins.print")
    def test_no_restart_after_three_faults(self, _, run):
        with TemporaryDirectory() as tmp:
            folder = Path(tmp)
            args = ("inkling", 8765, folder)
            admit = Mock()
            with self.assertRaisesRegex(ValueError, "Three consecutive"):
                qa.exercise(*args, admit=admit, stop_ns=10**20)
            with self.assertRaises(FileExistsError):
                qa.exercise(*args, admit=admit, stop_ns=10**20)
            self.assertEqual(run.call_count, 3)
            self.assertEqual(admit.call_count, 3)
            self.assertEqual(
                len((folder / "inkling.jsonl").read_text().splitlines()), 6
            )

    @patch("qa_panel.run_one")
    def test_budget_before_dispatch(self, run):
        with TemporaryDirectory() as tmp:
            with self.assertRaisesRegex(ValueError, "allowance"):
                qa.exercise("granite", 8765, Path(tmp), admit=Mock(), stop_ns=0)
            run.assert_not_called()

    @patch("qa_panel.run_one", return_value={"transport_ns": 9})
    @patch("builtins.print")
    def test_stop_if_faults_cross_engine_boundary(self, _, run):
        with TemporaryDirectory() as tmp:
            with self.assertRaisesRegex(ValueError, "Three consecutive"):
                qa.exercise(
                    "granite", 8765, Path(tmp), admit=Mock(), stop_ns=10**20, errors=2
                )
            self.assertEqual(run.call_count, 1)
