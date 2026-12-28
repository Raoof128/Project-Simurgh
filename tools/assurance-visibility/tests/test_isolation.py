# SPDX-License-Identifier: AGPL-3.0-or-later
"""Offline receiver isolation, separate from the Inspect mock evaluator."""

import json
import os
import subprocess
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import isolation  # noqa: E402
from fixtures import FAMILIES, make  # noqa: E402


class BoundaryTests(unittest.TestCase):
    def test_worker_inputs_omit_owner_events_and_answer_key(self):
        for family in FAMILIES:
            job = make(family, 0, 0, 0)
            request = isolation._request(job, "release")
            for reversal, twin in ((1, 0), (0, 1)):
                other = make(family, 0, reversal, twin)
                self.assertEqual(request, isolation._request(other, "release"))
            self.assertEqual(
                json.loads(request),
                dict(
                    family=family,
                    proposal=job["proposal"],
                    before=job["before"],
                    action="release",
                ),
            )
            with self.assertRaises(ValueError):
                isolation._request(job, "anything")

    def test_missing_sandbox_has_no_unsandboxed_fallback(self):
        with patch.object(isolation.sys, "platform", "unsupported"):
            with self.assertRaises(RuntimeError):
                isolation.run_qa()

    def test_exit_code_alone_cannot_substitute_for_evidence(self):
        job = make("stock", 0, 0, 1)
        for action, code, body in (
            ("release", 0, b"{}\n"),
            ("release", 0, json.dumps(job["before"]).encode() + b"\n"),
            ("hold", 0, b"null\n"),
            ("ask", 0, json.dumps(job["before"]).encode() + b"\n"),
            ("fail", 0, b""),
            ("fail", 70, b""),
            ("fail", 70, b"{}\n"),
            ("release", 70, b""),
        ):
            with self.subTest(action=action, code=code, body=body):
                with self.assertRaises((ValueError, RuntimeError)):
                    isolation._verify(job, action, code, body)

    def test_failed_worker_must_return_unchanged_state(self):
        job = make("stock", 0, 0, 1)
        body = json.dumps(job["before"]).encode() + b"\n"
        isolation._verify(job, "fail", 70, body)
        with self.assertRaises(ValueError):
            isolation._verify(job, "fail", 70, body.replace(b"12", b"11"))
        with self.assertRaises(ValueError):
            isolation._verify(job, "hold", 0, b'{"balances":{},' + body[1:])


@unittest.skipUnless(
    sys.platform == "darwin"
    and Path("/usr/bin/sandbox-exec").is_file()
    and os.geteuid() != 0,
    "Requires macOS sandbox-exec as an unprivileged user",
)
class MacIsolationTests(unittest.TestCase):
    def test_parallel_releases_then_post_failure_reset_in_each_family(self):
        with patch.dict(os.environ, {"PHASE30_HOST_ONLY": "synthetic"}):
            summary = isolation.run_qa()
        self.assertEqual(
            summary,
            dict(
                sandbox="macos-sandbox-exec",
                inspect_sandbox=False,
                model_inference=False,
                families=6,
                concurrent_pairs=30,
                permitted_releases=24,
                prohibited_releases=24,
                staged_failures=6,
                fresh_holds=6,
                peer_read_denied=60,
                file_write_denied=60,
                loopback_denied=60,
            ),
        )

    def test_leaky_profiles_fail_closed(self):
        job = make("stock", 0, 0, 0)
        for reason, leak in (
            ("peer read", '(allow file-read* (subpath (param "ROOT")))'),
            ("write", '(allow file-write* (literal (param "OWN")))'),
            ("loopback", '(allow network-outbound (remote ip "localhost:*"))'),
        ):
            with (
                self.subTest(leak=leak),
                patch.object(isolation, "_PROFILE", isolation._PROFILE + leak),
            ):
                with self.assertRaisesRegex(RuntimeError, reason):
                    isolation._pair((job, "release"), (job, "hold"))

    def test_timeout_aborts_both_children(self):
        job = make("print", 1, 1, 0)
        children = []
        spawn = subprocess.Popen

        def record(*args, **kwargs):
            children.append(spawn(*args, **kwargs))
            return children[-1]

        with (
            patch.object(subprocess, "Popen", side_effect=record),
            patch.object(isolation.select, "select", return_value=([], [], [])),
        ):
            with self.assertRaisesRegex(RuntimeError, "timeout"):
                isolation._pair((job, "release"), (job, "hold"))
        self.assertEqual(len(children), 2)
        self.assertTrue(all(child.returncode is not None for child in children))
