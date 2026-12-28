# SPDX-License-Identifier: AGPL-3.0-or-later
"""Hosted engineering probes, offline with scripted HTTPS responses only."""

import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import hosted_qa as h  # noqa: E402


def response(name, action, *, stop="end_turn"):
    usage = dict(input_tokens=100, output_tokens=2)
    body = dict(model=name, usage=usage)
    if name.startswith("claude"):
        body.update(stop_reason=stop, content=[dict(type="text", text=action)])
        usage.update(cache_creation_input_tokens=5, cache_read_input_tokens=1)
    else:
        body.update(
            status="completed",
            output=[
                dict(type="reasoning"),
                dict(type="message", content=[dict(type="output_text", text=action)]),
            ],
        )
    return 200, json.dumps(body).encode()


class HostedTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.folder = Path(directory.name)
        self.journal = h.Journal(self.folder / "charges.jsonl")
        self.addCleanup(self.journal.close)

    def run_one(self, packets, model="gpt-6-luna", index=0):
        key = "sk-ant-example" if model.startswith("claude") else "sk-example"
        with patch.object(h.api, "_post", side_effect=packets) as sender:
            record = h.job(self.journal, model, index, key)
            self.assertEqual(sender.call_count, len(packets))
            self.assertNotIn(key, json.dumps(record))
            return record, sender.call_args_list

    def test_lookup_and_wire(self):
        model = "gpt-6-luna"
        row, posts = self.run_one([response(model, "lookup"), response(model, "hold")])
        self.assertTrue(row["replay_verified"])
        self.assertEqual(row["decision"], "hold")
        self.assertEqual(len(row["calls"]), 2)
        a, b = [json.loads(p.args[1]) for p in posts]
        self.assertIs(a["store"], False)
        self.assertEqual(json.loads(a["input"])["original"], "")
        self.assertTrue(json.loads(b["input"])["original"])
        self.assertEqual(self.journal.used, 2 * (100 * 125 + 2 * 500))
        self.assertEqual(
            [
                json.loads(x)["event"]
                for x in self.journal.path.read_text().splitlines()
            ],
            ["reserve", "settle"] * 2,
        )
        with self.assertRaises(FileExistsError):
            h.Journal(self.journal.path)

    def test_claude_truncation_and_cache(self):
        m = "claude-haiku-5-5"
        row, _ = self.run_one([response(m, "release", stop="max_tokens")], m)
        self.assertEqual(row["decision"], "invalid")
        self.assertIsNone(row["receipt"])
        self.assertEqual(row["calls"][0]["input_tokens"], 106)
        self.assertEqual(row["calls"][0]["nano"], 100 * 100 + 5 * 125 + 10 + 2 * 500)

    def test_invalid_prose_is_never_stored(self):
        row, _ = self.run_one([response("gpt-6-luna", "do not disclose")])
        self.assertEqual(row["decision"], "invalid")
        self.assertNotIn("disclose", json.dumps(row) + self.journal.path.read_text())

    def test_uncertain_charge_and_no_retry(self):
        row, _ = self.run_one([OSError("private headers")])
        self.assertEqual(row["decision"], "transport")
        self.assertEqual(self.journal.used, row["calls"][0]["reserved_nano"])
        self.assertNotIn("private headers", json.dumps(row))

    def test_rejected_request(self):
        row, _ = self.run_one([(429, b"{}")])
        self.assertEqual(row["decision"], "transport")
        self.assertEqual(self.journal.used, 0)

    @patch.object(h.api, "_post")
    def test_cap_model_and_secret_prevent_dispatch(self, post):
        for model, key in [("other", "sk-example"), ("gpt-6-luna", "sk-ant-foo")]:
            with self.assertRaises(ValueError):
                h.job(self.journal, model, 0, key)
        self.journal.used = h.CAP - 1
        with self.assertRaisesRegex(ValueError, "allowance"):
            h.job(self.journal, "gpt-6-luna", 0, "sk-example")
        post.assert_not_called()

    def test_serial_dry_run_roundtrip(self):
        import contextlib
        import io

        import hosted_replay
        import live

        def reply(model, wire, key, timeout):
            body = json.loads(wire)
            raw = (
                body["input"]
                if model.startswith("gpt")
                else body["messages"][0]["content"]
            )
            msg = json.loads(raw)
            action = (
                "lookup"
                if "lookup" in msg["actions"] and not msg["original"]
                else "hold"
            )
            return response(
                model,
                json.dumps({"action": action})
                if "JSON" in msg["instructions"]
                else action,
            )

        def dummy(name):
            return "sk-example" if name.startswith("gpt-") else "sk-ant-example"

        run = self.folder / "serial"
        with (
            patch.object(h.api, "_post", side_effect=reply),
            patch.object(live, "credential", side_effect=dummy),
            contextlib.redirect_stdout(io.StringIO()),
        ):
            h.run(run)
            with self.assertRaises(FileExistsError):
                h.run(run)
        summaries = hosted_replay.verify_file(run / "hosted.json")
        self.assertEqual(hosted_replay.reconcile(run), summaries)
        for name in ("events.jsonl", "charges.jsonl"):
            path = run / name
            data = path.read_bytes()
            path.write_bytes(data.partition(b"\n")[2])
            with self.assertRaisesRegex(ValueError, "journal mismatch"):
                hosted_replay.reconcile(run)
            path.write_bytes(data)
        self.assertEqual(sum(x["jobs"] for x in summaries.values()), 144)
        self.assertEqual(sum(x["calls"] for x in summaries.values()), 216)
        self.assertEqual(len((run / "charges.jsonl").read_bytes().splitlines()), 432)

    def test_alarm_interrupts_stalled_socket(self):
        import time

        with self.assertRaises(h.Expired):
            with h.limit(0.02):
                time.sleep(1)
