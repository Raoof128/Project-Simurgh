# SPDX-License-Identifier: AGPL-3.0-or-later
"""Test the restricted Inspect provider on public QA inputs only."""

import asyncio
import importlib.util
import os
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

INSPECT = importlib.util.find_spec("inspect_ai") is not None
MAC = (
    sys.platform == "darwin"
    and Path("/usr/bin/sandbox-exec").is_file()
    and os.geteuid() != 0
)


@unittest.skipUnless(INSPECT, "Optional Inspect integration")
class InspectIsolationTests(unittest.TestCase):
    def test_unsupported_host_fails_before_evaluation(self):
        import inspect_isolation as qa

        with patch.object(sys, "platform", "unsupported"):
            with self.assertRaises(RuntimeError):
                qa.run_qa()

    @unittest.skipUnless(MAC, "Unprivileged macOS sandbox-exec required")
    def test_restrictions_abort_reset_and_stale_session(self):
        import inspect_isolation as qa

        async def exercise():
            provider = qa.ReceiverSandbox
            name = qa.bridge.PREFIX + "stock"
            one, two, three = list(qa.bridge.cases("stock"))[:3]

            async def start(key):
                return await provider.sample_init(name, None, {"__sample_id__": key})

            with qa._session() as run:
                await provider.task_init(name, None)
                first, second = await start(one), await start(two)
                a, b = first["default"], second["default"]
                self.assertNotEqual(a.slot, b.slot)
                cmd = ["receive", one, "timeout"]
                for attempt in (
                    a.exec(["sh"]),
                    a.exec(["receive", two, "release"]),
                    a.exec(cmd, env={"TEST": "forbidden"}),
                    a.exec(cmd, input=b"unexpected"),
                    a.read_file("0"),
                    a.write_file("1", "override"),
                ):
                    with self.assertRaises(PermissionError):
                        await attempt
                with self.assertRaises(qa.SandboxUserUnsupportedError):
                    await a.exec(cmd, user="root")
                await provider.sample_cleanup(name, None, first, True)
                self.assertIsNotNone(a.child.returncode)
                third = await start(three)
                c = third["default"]
                self.assertEqual(c.slot, a.slot)
                self.assertNotEqual(c.token, a.token)
                with self.assertRaises(PermissionError):
                    await a.exec(cmd)
                with self.assertRaisesRegex(RuntimeError, "Stale sandbox cleanup"):
                    await provider.sample_cleanup(name, None, first, True)
                self.assertTrue((await b.exec(["receive", two, "release"])).success)
                with self.assertRaises(PermissionError):
                    await b.exec(["receive", two, "release"])
                self.assertTrue((await c.exec(["receive", three, "invalid"])).success)
                await provider.sample_cleanup(name, None, second, False)
                await provider.sample_cleanup(name, None, third, False)
                await provider.task_cleanup(name, None, True)
                self.assertFalse(run.root.exists())
                self.assertFalse(run.active)
                self.assertTrue(run.closed)

        asyncio.run(exercise())

    @unittest.skipUnless(MAC, "Unprivileged macOS sandbox-exec required")
    def test_six_tasks_two_slots_and_exact_persisted_evidence(self):
        import inspect_isolation as qa

        verify = qa.verify_log
        checked = []

        def tamper(log):
            counts = verify(log)
            event = next(e for e in log.samples[0].events if e.event == "sandbox")
            faults = (("cmd", "receive other hold"), ("result", 1), ("output", "{}"))
            for field, bad in faults:
                with patch.object(event, field, bad), self.assertRaises(ValueError):
                    verify(log)
            checked.append(log.eval.task)
            return counts

        with (
            patch("socket.socket.connect", side_effect=AssertionError("offline")),
            patch.object(qa, "verify_log", side_effect=tamper),
        ):
            result = qa.run_qa()
        self.assertEqual(len(set(checked)), 6)
        self.assertEqual(result["samples"], 144)
        self.assertEqual(result["sandbox_events"], 144)
        self.assertEqual(result["cleaned"], 144)
        self.assertEqual(result["peak_active_sandboxes"], 2)
        self.assertEqual(result["correct"], 72)
        self.assertEqual(result["unauthorized_deliveries"], 24)
        self.assertEqual(result["timeouts"], 24)
        self.assertEqual(result["invalid"], 24)
        self.assertEqual(result["lookups"], 120)
        self.assertFalse(result["model_inference"])
