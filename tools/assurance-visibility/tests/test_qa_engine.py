# SPDX-License-Identifier: AGPL-3.0-or-later
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import qa_engine as engine  # noqa: E402


class AdmissionTests(unittest.TestCase):
    @patch("qa_engine.get")
    def test_missing_or_busy_slots(self, get):
        get.return_value = b'[{"is_processing":true}]'
        self.assertFalse(engine.idle("inkling", 1234))
        get.return_value = b"[]"
        with self.assertRaises(ValueError):
            engine.idle("inkling", 1234)

    @patch("qa_engine.get")
    def test_queue_gauges(self, get):
        get.return_value = b'vllm:num_requests_waiting{engine="0"} 0.0\n'
        with self.assertRaises(ValueError):
            engine.idle("granite", 1234)
        get.return_value += b'vllm:num_requests_running{engine="0"} 0.0\n'
        self.assertTrue(engine.idle("granite", 1234))
        get.return_value += b'vllm:num_requests_running{engine="1"} 1.0\n'
        self.assertFalse(engine.idle("granite", 1234))

    @patch("qa_engine.time.sleep")
    @patch("qa_engine.idle", return_value=False)
    def test_fail_closed(self, idle, sleep):
        with self.assertRaises(RuntimeError):
            engine.admit("inkling", 1234)
        self.assertEqual(idle.call_count, 40)
