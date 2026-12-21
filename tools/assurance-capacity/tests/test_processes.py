"""Crash recovery and races with actual processes at host-defined barriers."""

import multiprocessing as mp
import os
import sys
import tempfile
import unittest
from contextlib import contextmanager
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from capacity import CapacityLedger
from predecessor import contracts

ACTIONS = contracts.actions("job_tickets")


def worker(root, key, barrier, ready, resume):
    host = CapacityLedger(root, ACTIONS, 1)

    def pause():
        if ready is None:
            os._exit(81)
        ready.set()
        if not resume.wait(20):
            raise TimeoutError("barrier wait")

    host.propose(host.handle(), ACTIONS[key], **{barrier: pause})


class ProcessTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name) / "task"
        self.host = CapacityLedger(self.root, ACTIONS, 1, create=True)
        self.ctx = mp.get_context("spawn")

    @contextmanager
    def paused(self, barrier, key="A", *, crash=False):
        ready = None if crash else self.ctx.Event()
        resume = self.ctx.Event()
        process = self.ctx.Process(
            target=worker, args=(self.root, key, barrier, ready, resume)
        )
        process.start()
        try:
            if not crash:
                self.assertTrue(ready.wait(10), "barrier not reached")
            yield
            resume.set()
            process.join(10)
            self.assertEqual(process.exitcode, 81 if crash else 0)
        finally:
            resume.set()
            if process.is_alive():
                process.kill()
                process.join(5)
            process.close()

    def restart_after_crash(self, barrier):
        with self.paused(barrier, crash=True):
            pass
        self.host = CapacityLedger(self.root, ACTIONS, 1)

    def send_b(self):
        return self.host.propose(self.host.handle(), ACTIONS["B"])

    def test_survivor_reuses_capacity_while_old_worker_is_paused(self):
        with self.paused("after_admit"):
            self.assertEqual(self.send_b(), "blocked")
            self.host.cancel("A")
            self.host.checkpoint(True)
            self.assertEqual(self.send_b(), "observed")
        snap = self.host.snapshot()
        self.assertEqual(snap["effects"], ["B"])
        self.assertEqual(len(snap["arrivals"]), 1)
        self.assertEqual(snap["events"][-1]["kind"], "suppressed")

    def test_release_wins_even_before_receiver_is_called(self):
        with self.paused("after_release"):
            self.assertEqual(self.host.snapshot()["arrivals"], [])
            self.host.cancel("A")
            self.assertEqual(self.send_b(), "blocked")
        self.assertEqual(self.host.snapshot()["effects"], ["A"])

    def test_two_claimants_for_recovered_slot(self):
        with self.paused("after_admit"):
            self.host.cancel("A")
            with self.paused("after_admit", "B"):
                self.assertEqual(self.send_b(), "unknown")
                self.host.cancel("A")
        snap = self.host.snapshot()
        self.assertEqual(snap["effects"], ["B"])
        self.assertEqual(len(snap["arrivals"]), 1)

    def test_crash_before_admission_commit_leaves_no_intent(self):
        self.restart_after_crash("before_commit")
        self.assertEqual(self.host.snapshot()["reserved"], [])
        self.assertEqual(self.send_b(), "observed")

    def test_dead_worker_pending_requires_explicit_cancellation(self):
        self.restart_after_crash("after_admit")
        self.assertEqual(self.send_b(), "blocked")
        self.host.cancel("A")
        self.host = CapacityLedger(self.root, ACTIONS, 1)
        self.assertEqual(self.send_b(), "observed")
        self.assertEqual(self.host.snapshot()["effects"], ["B"])

    def test_dead_worker_released_no_automatic_retry(self):
        self.restart_after_crash("after_release")
        self.host.cancel("A")
        self.assertEqual(self.host.reconcile("A"), "unknown")
        self.assertEqual(self.send_b(), "blocked")
        self.assertEqual(self.host.snapshot()["arrivals"], [])

    def test_dead_worker_after_receipt(self):
        self.restart_after_crash("after_receive")
        self.host.cancel("A")
        self.assertEqual(self.host.reconcile("A"), "observed")
        self.assertEqual(self.send_b(), "blocked")
        self.assertEqual(len(self.host.snapshot()["arrivals"]), 1)
