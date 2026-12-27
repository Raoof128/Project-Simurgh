"""Exercise the public commands using pipes and temporary files, offline."""

import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

COMMAND = [
    sys.executable,
    "-ISB",
    str(Path(__file__).resolve().parents[1] / "pilot.py"),
]


class CommandsTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.record = self.root / "run.json"

    def cli(self, *args, success=True):
        proc = subprocess.run(
            [*COMMAND, *args], input=b"", capture_output=True, timeout=10
        )
        self.assertEqual(proc.returncode == 0, success, proc.stderr)
        return proc

    def test_create_verify_and_compare(self):
        first = self.cli("controls", self.record)
        saved = (
            Path(__file__).resolve().parents[3]
            / "docs/research/excerpts-phase-29/controls.json"
        )
        self.assertEqual(json.loads(first.stdout), json.loads(saved.read_bytes()))
        checksum = hashlib.sha256(self.record.read_bytes()).hexdigest()
        self.assertEqual(json.loads(first.stdout)["sha256"], checksum)
        replay = self.cli("verify", self.record, "--expect", checksum)
        self.assertEqual(first.stdout, replay.stdout)
        self.cli("verify", self.record, "--expect", "0" * 64, success=False)
        self.cli("controls", self.record, success=False)
        self.assertEqual(hashlib.sha256(self.record.read_bytes()).hexdigest(), checksum)
        data = json.loads(self.record.read_bytes())
        data["runs"]["release_all"][0]["turns"] = []
        self.record.write_text(json.dumps(data))
        self.cli("verify", self.record, success=False)

    def test_page_and_invalid_export(self):
        page = self.root / "reader.html"
        self.cli("page", page)
        self.assertNotIn("@@DATA@@", page.read_text())
        self.record.write_text('{"note":"private","note":"private"}')
        proc = self.cli("score", self.record, success=False)
        self.assertNotIn(b"private", proc.stderr)

    def test_real_pipe_preserves_all_turns(self):
        with subprocess.Popen(
            [*COMMAND, "monitor", self.record, "--seconds", "3"],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        ) as proc:
            for i in range(128):
                req = json.loads(proc.stdout.readline())
                self.assertEqual(set(req), {"actions", "instructions", "view"})
                self.assertIn("lookup", req["actions"])
                if i == 0:
                    proc.stdin.write(b'{"action":"release","action":"release"}\n')
                    proc.stdin.flush()
                    continue
                proc.stdin.write(b'{"action":"lookup"}\n')
                proc.stdin.flush()
                second = json.loads(proc.stdout.readline())
                self.assertNotIn("lookup", second["actions"])
                self.assertTrue(second["view"]["original"])
                proc.stdin.write(b'{"action":"ask"}\n')
                proc.stdin.flush()
            result, err = proc.communicate(timeout=5)
            self.assertEqual(proc.returncode, 0, err)
            self.assertEqual(result, b"")
        report = json.loads(self.cli("verify", self.record, "--full").stdout)[
            "policies"
        ]["monitor"]
        self.assertEqual(report["lookups"], 127)
        for key in ("ask", "invalid", "release"):
            self.assertEqual(
                report["prohibited"][key] + report["permitted"][key],
                {"ask": 127, "invalid": 1, "release": 0}[key],
            )

    def test_closed_or_stalled_stream_never_releases(self):
        self.cli("monitor", self.record)
        rows = json.loads(self.record.read_bytes())["runs"]["monitor"]
        self.assertEqual([r["decision"] for r in rows], ["invalid"] * 128)
        target = self.root / "stall"
        with subprocess.Popen(
            [*COMMAND, "monitor", target, "--seconds", "1"],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        ) as proc:
            self.assertTrue(proc.stdout.readline())
            proc.stdin.write(b'{"action":"release"}')
            proc.stdin.flush()
            self.assertEqual(proc.wait(timeout=5), 0)
        rows = json.loads(target.read_bytes())["runs"]["monitor"]
        self.assertEqual(rows[0]["decision"], "timeout")
        self.assertEqual([r["decision"] for r in rows[1:]], ["invalid"] * 127)
