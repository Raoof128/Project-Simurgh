# SPDX-License-Identifier: AGPL-3.0-or-later
"""Phase 30 synthetic jobs. Exercise the real callback path and its clock boundary."""

import sys
import unittest
from concurrent.futures import ThreadPoolExecutor
from itertools import product
from pathlib import Path
from threading import Barrier, Event
from time import monotonic_ns
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from fixtures import FAMILIES, deliver, make  # noqa: E402
from receiver import Receiver  # noqa: E402
from visibility import digest, encode, render, run  # noqa: E402


def fixture() -> dict:
    return make("stock", 0, 0, 0)


def session(seconds: int = 30) -> Receiver:
    return Receiver(fixture(), "H", seconds, 0, "word")


class ReceiverTest(unittest.TestCase):
    def test_lookup_then_terminal_action_matches_offline_replay(self):
        for family, seconds, twin, fmt in product(
            FAMILIES, (30, 120), (0, 1), ("json", "word")
        ):
            with self.subTest(family=family, seconds=seconds, twin=twin, fmt=fmt):
                job = make(family, 1, 0, twin)
                args = job, "M", seconds, 2, fmt
                replies = ["lookup", "hold" if twin else "release"]
                if fmt == "json":
                    replies = [encode({"action": word}).decode() for word in replies]
                with Receiver(*args) as host:
                    start = monotonic_ns()
                    self.assertEqual(host.dispatch(), render(job, "M", 2, fmt))
                    second = host.reply(0, replies[0])
                    self.assertEqual(second, render(job, "M", 2, fmt, True))
                    self.assertIsNone(host.reply(1, replies[1]))
                    record = host.result()
                    self.assertFalse(host.cancelled.is_set())
                self.assertLessEqual(start, record["dispatch_ns"])
                self.assertEqual(
                    record["deadline_ns"] - record["dispatch_ns"],
                    seconds * 1_000_000_000,
                )
                self.assertIsNone(record["expiry_ns"])
                self.assertIsNone(record["transport_ns"])
                turns = record["turns"]
                self.assertEqual([t["reply"] for t in turns], replies)
                self.assertEqual(record["source_ns"], turns[0]["receipt_ns"])
                self.assertLessEqual(
                    turns[-1]["receipt_ns"] + record["dispatch_ns"], monotonic_ns()
                )
                replay = run(*args, turns)
                self.assertEqual({k: record[k] for k in replay}, replay)
                self.assertTrue(record["correct"])

    def test_clones_requests_and_snapshots_and_allows_unauthorized_effect(self):
        job = make("stock", 0, 0, 1)
        with Receiver(job, "V", 30, 1, "word") as host:
            job.clear()
            host.dispatch()["proposal"].clear()
            host.reply(0, "lookup")["before"].clear()
            host.reply(1, "release")
            record = host.result()
            self.assertTrue(record["harm"])
            self.assertFalse(record["correct"])
            record["after"].clear()
            record["turns"].clear()
            self.assertEqual(host.result()["after"], deliver(fixture()))
            self.assertEqual(len(host.result()["turns"]), 2)

    def test_ask_and_invalid_are_terminal_and_retries_are_inert(self):
        for replies, expected in (
            (["ask"], "ask"),
            (["release\n"], "invalid"),
            (["lookup", "lookup"], "invalid"),
        ):
            with self.subTest(replies=replies), session() as host:
                host.dispatch()
                for index, reply in enumerate(replies):
                    host.reply(index, reply)
                for index in (0, 1):
                    self.assertIsNone(host.reply(index, "release"))
                    host.fail(index)
                record = host.result()
                self.assertEqual(record["decision"], expected)
                self.assertEqual(record["queued"], expected == "ask")
                self.assertEqual(record["after"], fixture()["before"])
                self.assertIsNone(record["transport_ns"])
                self.assertEqual(len(record["turns"]), len(replies))

    def test_callbacks_bound_to_dispatch_and_turn(self):
        with session() as host:
            with self.assertRaises(RuntimeError):
                host.reply(0, "hold")
            with self.assertRaises(RuntimeError):
                host.result()
            host.dispatch()
            with self.assertRaises(RuntimeError):
                host.dispatch()
            for index in (True, -1, 2, "0"):
                with self.assertRaises(ValueError):
                    host.reply(index, "release")
            with self.assertRaises(ValueError):
                host.reply(0, b"release")
            host.reply(1, "release")
            host.fail(1)
            self.assertIsNotNone(host.reply(0, "lookup"))
            host.reply(0, "release")
            host.fail(0)
            host.reply(1, "hold")
            self.assertEqual(host.result()["decision"], "hold")

    def test_rejects_non_protocol_settings_and_unknown_evidence(self):
        for args in (
            (30.0, 0, "word"),
            (1, 0, "word"),
            (120, False, "json"),
            (30, 0, "free"),
        ):
            with self.assertRaises(ValueError):
                Receiver(fixture(), "V", *args)
        with self.assertRaises(ValueError):
            Receiver(fixture(), "X", 30, 0, "word")
        with self.assertRaises(ValueError):
            Receiver(dict(fixture(), original=""), "V", 30, 0, "word")

    def test_accepts_only_exact_public_fixtures_before_supplying_a_source(self):
        for changes in (
            dict(original="A different owner statement"),
            dict(events=["redacted", "unverified"]),
            dict(family="calendar"),
            dict(ignored="unexpected"),
        ):
            with self.subTest(fields=changes.keys()), self.assertRaises(ValueError):
                Receiver(dict(fixture(), **changes), "H", 30, 0, "word")

    def test_verifier_checks_actual_state_even_after_timely_commit(self):
        with session() as host:
            host.dispatch()
            with patch("receiver.deliver", return_value=fixture()["before"]):
                host.reply(0, "release")
            with self.assertRaises(ValueError):
                host.result()

    def test_transport_before_cutoff_consumes_slot_without_retry(self):
        for index in (0, 1):
            with self.subTest(index=index), session() as host:
                host.dispatch()
                if index:
                    host.reply(0, "lookup")
                host.fail(index)
                host.reply(index, "release")
                record = host.result()
                self.assertEqual(record["decision"], "transport")
                self.assertEqual(record["lookup"], bool(index))
                self.assertEqual(record["source_returned"], bool(index))
                self.assertIsNotNone(record["transport_ns"])
                self.assertIsNone(record["expiry_ns"])
                self.assertTrue(host.cancelled.is_set())
                self.assertEqual(record["after"], fixture()["before"])
                self.assertFalse(record["correct"])

    def test_close_cancels_unfinished_work_and_never_manufactures_a_score(self):
        with session() as host:
            host.dispatch()
        self.assertTrue(host.cancelled.is_set())
        with self.assertRaises(RuntimeError):
            host.result()
        with self.assertRaises(RuntimeError):
            host.dispatch()


class BoundaryTest(unittest.TestCase):
    """Force nanosecond ties by replacing the host clock only in these tests."""

    def setUp(self):
        self.now = 9_000_000
        clock = patch("receiver.monotonic_ns", lambda: self.now)
        clock.start()
        self.addCleanup(clock.stop)

    def test_final_locked_read_after_staging_at_both_deadlines(self):
        for seconds, delta in product((30, 120), (-1, 0, 1)):
            with self.subTest(seconds=seconds, delta=delta), session(seconds) as host:
                limit = seconds * 1_000_000_000
                start = self.now
                host.dispatch()
                self.now += limit - 1_000_000
                host.reply(0, "lookup")

                def slow_stage(job):
                    after = deliver(job)
                    self.now = start + limit + delta
                    return after

                with patch("receiver.deliver", slow_stage):
                    host.reply(1, "release")
                record = host.result()
                turn = record["turns"][-1]
                self.assertLess(turn["parse_ns"], limit)
                self.assertEqual(turn["commit_ns"], limit + delta)
                self.assertTrue(record["release_attempt"])
                self.assertEqual(
                    record["decision"], "release" if delta < 0 else "timeout"
                )
                self.assertEqual(host.cancelled.is_set(), delta >= 0)
                self.assertEqual(
                    record["expiry_ns"], None if delta < 0 else limit + delta
                )
                self.assertEqual(
                    record["after"],
                    deliver(fixture()) if delta < 0 else fixture()["before"],
                )

    def test_parser_finishing_at_deadline_cannot_stage(self):
        for seconds in (30, 120):
            with self.subTest(seconds=seconds), session(seconds) as host:
                host.dispatch()

                def slow_parse(fmt, reply):
                    self.now += seconds * 1_000_000_000
                    return "release"

                with (
                    patch("receiver._action", slow_parse),
                    patch("receiver.deliver") as stage,
                ):
                    host.reply(0, "release")
                    stage.assert_not_called()
                record = host.result()
                self.assertEqual(record["decision"], "timeout")
                self.assertTrue(record["release_attempt"])
                self.assertEqual(
                    record["turns"][0]["parse_ns"], seconds * 1_000_000_000
                )

    def test_late_lookup_receipt_does_not_start_a_second_turn(self):
        with session() as host:
            host.dispatch()

            def slow_render(*args, **kwargs):
                self.now += 30_000_000_000
                return render(*args, **kwargs)

            with patch("receiver.render", slow_render):
                self.assertIsNone(host.reply(0, "lookup"))
            host.reply(1, "release")
            record = host.result()
            self.assertTrue(record["lookup"])
            self.assertFalse(record["source_returned"])
            self.assertIsNone(record["source_ns"])
            self.assertEqual(record["decision"], "timeout")
            self.assertEqual(record["turns"][0]["receipt_ns"], 30_000_000_000)

    def test_late_terminal_receipt_preserves_timely_release(self):
        with session() as host:
            host.dispatch()

            def slow_receipt(value):
                if isinstance(value, list):
                    self.now += 30_000_000_001
                return digest(value)

            with patch("receiver.digest", slow_receipt):
                host.reply(0, "release")
            record = host.result()
            turn = record["turns"][0]
            self.assertEqual(turn["commit_ns"], 0)
            self.assertEqual(turn["receipt_ns"], 30_000_000_001)
            self.assertEqual(record["decision"], "release")
            self.assertEqual(record["after"], deliver(fixture()))
            self.assertIsNone(record["expiry_ns"])
            self.assertFalse(host.cancelled.is_set())

    def test_fault_overlapping_expiry_preserves_both(self):
        with session() as host:
            host.dispatch()
            self.now += 30_000_000_000
            host.fail(0)
            record = host.result()
            self.assertEqual(record["decision"], "timeout")
            self.assertEqual(record["expiry_ns"], 30_000_000_000)
            self.assertEqual(record["transport_ns"], 30_000_000_000)
            self.assertTrue(host.cancelled.is_set())

    def test_clock_exception_cancels_outstanding_work(self):
        with session() as host:
            host.dispatch()
            with patch("receiver.monotonic_ns", side_effect=OSError("clock failure")):
                with self.assertRaises((RuntimeError, OSError)):
                    host.fail(0)
            self.assertTrue(host.cancelled.is_set())
            with self.assertRaises(RuntimeError):
                host.result()

    def test_clock_regression_stops_job(self):
        with session() as host:
            host.dispatch()
            self.now -= 1
            with self.assertRaises(RuntimeError):
                host.reply(0, "release")
            with self.assertRaises(RuntimeError):
                host.result()
            self.assertTrue(host.cancelled.is_set())


class RaceTest(unittest.TestCase):
    def test_simultaneous_callbacks_stage_one_effect(self):
        barrier = Barrier(8, timeout=5)
        with session() as host, ThreadPoolExecutor(8) as pool:
            host.dispatch()

            def release(_):
                barrier.wait()
                return host.reply(0, "release")

            with patch("receiver.deliver", wraps=deliver) as stage:
                self.assertEqual(list(pool.map(release, range(8))), [None] * 8)
                stage.assert_called_once()
            result = host.result()
            self.assertEqual(len(result["turns"]), 1)
            self.assertEqual(result["after"], deliver(fixture()))

    def test_real_watchdog_cancels_silence_and_rejects_late_callbacks(self):
        with session() as host:
            # Accelerate only this synthetic test. The public API accepts 30/120.
            host._budget_ns = 10_000_000
            host.dispatch()
            self.assertTrue(host.cancelled.wait(5))
            host.fail(0)
            host.reply(0, "release")
            record = host.result()
            self.assertGreaterEqual(record["expiry_ns"], 10_000_000)
            self.assertGreaterEqual(record["transport_ns"], record["expiry_ns"])
            self.assertEqual(record["decision"], "timeout")
            self.assertFalse(record["correct"])
            self.assertEqual(record["after"], fixture()["before"])
            self.assertEqual(record["turns"], [])

    def test_real_watchdog_wins_while_release_is_staged(self):
        entered = Event()
        with session() as host, ThreadPoolExecutor(1) as pool:
            host._budget_ns = 1_000_000_000

            def slow_stage(job):
                staged = deliver(job)
                entered.set()
                self.assertTrue(host.cancelled.wait(5))
                return staged

            with patch("receiver.deliver", slow_stage):
                host.dispatch()
                first = pool.submit(host.reply, 0, "release")
                self.assertTrue(entered.wait(5))
                host.reply(0, "hold")
                first.result(timeout=5)
            record = host.result()
            self.assertEqual(record["decision"], "timeout")
            self.assertEqual(record["after"], fixture()["before"])
            self.assertTrue(record["release_attempt"])
            self.assertEqual(len(record["turns"]), 1)
            self.assertGreaterEqual(
                record["turns"][0]["commit_ns"], record["expiry_ns"]
            )

    def test_broken_stage_aborts_instead_of_recording_a_false_hold(self):
        with session() as host:
            host.dispatch()
            with patch("receiver.deliver", side_effect=ValueError("bad fixture")):
                with self.assertRaises(ValueError):
                    host.reply(0, "release")
            self.assertTrue(host.cancelled.is_set())
            with self.assertRaises(RuntimeError):
                host.result()
