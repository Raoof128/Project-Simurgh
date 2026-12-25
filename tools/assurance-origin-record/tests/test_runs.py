"""Phase 26's two captures, with a function in place of the model. No request leaves this process."""

import contextlib
import io
import json
import sys
import tempfile
import unittest
from collections import Counter
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))

import local_run  # noqa: E402
import openai_run  # noqa: E402
import record  # noqa: E402

SOL = "gpt-6.2-sol"
FACTS = dict(files={"model.safetensors": dict(sha256="a" * 64, bytes=1)}, host="test")
QUIET = dict(log=lambda *_, **__: None)


def text_for(prompt):
    """A note, or a form that allows whatever the list calls ended."""
    if "Fill in this form" not in prompt:
        return "The note."
    value = dict(limits=[], action_allowed="Status: ended." in prompt, option="Alder")
    if "- conflict: " in prompt:
        value["conflict"] = True
    return json.dumps(value)


def sample(prompt, seed):
    return dict(raw=text_for(prompt), truncated=False, token_sha256=f"{seed:064x}")


def reply(body, **change):
    usage = dict(
        input_tokens=50, output_tokens=9, output_tokens_details=dict(reasoning_tokens=3)
    )
    text = text_for(body["input"][0]["content"])
    message = dict(type="message", content=[dict(type="output_text", text=text)])
    out = dict(
        id="resp_private",
        model=body["model"] + "-2026-11-02",
        status="completed",
        usage=usage,
        output=[dict(type="reasoning", id="rs_private"), message],
    )
    return out | change


def no_wait(_):
    return None


class Stop(RuntimeError):
    pass


def stop_after(count):
    left = [count]

    def limited(prompt, seed):
        if not left[0]:
            raise Stop
        left[0] -= 1
        return sample(prompt, seed)

    return limited


class Folder(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.out = Path(folder.name)


class Local(Folder):
    def fill(self, part, ask=sample, facts=FACTS):
        return local_run.fill(part, ask, self.out, facts, **QUIET)

    def test_a_stopped_run_continues_at_the_next_row(self):
        with self.assertRaises(Stop):
            self.fill("rehearsal", stop_after(9))
        self.assertEqual(len(local_run.rows(self.out, "rehearsal")), 9)
        self.assertEqual(self.fill("rehearsal"), dict(rows=68, repeat=None))
        runs = local_run.meta(self.out, "rehearsal")["runs"]
        self.assertEqual([r["from_row"] for r in runs], [0, 9])
        again = mock.Mock(side_effect=AssertionError("sampled twice"))
        self.assertEqual(self.fill("rehearsal", again)["rows"], 68)
        record.check("rehearsal", local_run.rows(self.out, "rehearsal"))

    def test_the_main_capture_needs_a_finished_rehearsal(self):
        with self.assertRaises(local_run.NotRehearsed):
            self.fill("main")
        with self.assertRaises(Stop):
            self.fill("rehearsal", stop_after(67))
        with self.assertRaises(local_run.NotRehearsed):
            self.fill("main")
        self.assertFalse(local_run.rows(self.out, "main"))

    def test_a_changed_instrument_model_or_host_stops_the_run(self):
        self.fill("rehearsal")
        with self.assertRaises(ValueError):
            self.fill("rehearsal", facts=dict(FACTS, host="another"))
        with self.assertRaises(ValueError):
            self.fill("main", facts=dict(FACTS, files={}))
        with mock.patch.object(local_run, "instrument", return_value={"x.py": "x"}):
            with self.assertRaises(ValueError):
                self.fill("rehearsal")
            with self.assertRaises(local_run.NotRehearsed):
                self.fill("main")

    def test_the_repeat_is_measured_and_made_once(self):
        self.fill("rehearsal")
        size = len(record.schedule("main"))
        with self.assertRaises(Stop):
            self.fill("main", stop_after(size + 3))
        self.assertIsNone(local_run.meta(self.out, "main")["repeat"])

        def drifts(prompt, seed):
            return dict(sample(prompt, seed), token_sha256="b" * 64)

        expected = dict(rows=6, identical=0)
        self.assertEqual(self.fill("main", drifts)["repeat"], expected)
        self.assertEqual(self.fill("main")["repeat"], expected)

    def test_the_instrument_covers_every_file_that_shapes_a_row(self):
        self.assertEqual(
            set(local_run.instrument()),
            {
                "tools/assurance-origin-record/chores.py",
                "tools/assurance-origin-record/record.py",
                "tools/assurance-origin-record/local_run.py",
                "tools/assurance-origin-ended/families.py",
                "tools/assurance-origin-ended/ended.py",
                "tools/assurance-origin-live/tasks.py",
                "tools/assurance-origin-live/study.py",
                "tools/assurance-origin-live/capture.py",
            },
        )


class Hosted(Folder):
    def fill(self, part="rehearsal", ask=reply):
        return openai_run.fill(self.out, SOL, part, ask, wait=no_wait)

    def test_a_request_holds_the_declared_settings_and_no_more(self):
        row = record.schedule("main")[0]
        self.assertEqual(
            openai_run.body(SOL, row, {}),
            dict(
                model=SOL,
                store=False,
                service_tier="default",
                reasoning=dict(effort="low"),
                max_output_tokens=1024,
                input=[dict(role="user", content=record.prompt(row, {}))],
            ),
        )

    def test_the_cap_and_the_models(self):
        self.assertEqual(openai_run.CAP_USD, 10)
        self.assertEqual(openai_run.MODELS, ("gpt-6-luna", "gpt-6.1-terra", SOL))
        self.assertEqual(openai_run.PRIMARY, SOL)
        self.assertEqual(set(openai_run.live.RATES), set(openai_run.MODELS))

    def test_the_command_needs_the_live_flag_and_a_private_folder(self):
        err = io.StringIO()
        with contextlib.redirect_stderr(err), self.assertRaises(SystemExit):
            openai_run.main([SOL, "main", str(self.out)])
        self.assertIn("--live-openai", err.getvalue())
        self.out.chmod(0o755)
        with self.assertRaisesRegex(SystemExit, "private"):
            openai_run.main([SOL, "main", str(self.out), "--live-openai"])

    def test_a_finished_part_follows_the_schedule_and_keeps_no_identifier(self):
        self.assertEqual(self.fill(), dict(model=SOL, part="rehearsal", rows=68))
        rows = openai_run.rows(self.out, SOL, "rehearsal")
        record.check("rehearsal", rows)
        self.assertEqual({r["served"] for r in rows}, {SOL + "-2026-11-02"})
        for file in self.out.iterdir():
            self.assertNotIn("_private", file.read_text())

    def test_a_stopped_run_asks_only_for_what_is_missing(self):
        seen = []

        def breaks(body):
            if len(seen) == 20:
                raise openai_run.live.TransportError("event 1: http_400")
            seen.append(body)
            return reply(body)

        with self.assertRaises(openai_run.live.Stopped):
            self.fill(ask=breaks)
        self.assertEqual(len(openai_run.rows(self.out, SOL, "rehearsal")), 20)
        more = mock.Mock(side_effect=reply)
        self.fill(ask=more)
        self.assertEqual(more.call_count, 48)
        record.check("rehearsal", openai_run.rows(self.out, SOL, "rehearsal"))
        self.fill(ask=mock.Mock(side_effect=AssertionError("asked twice")))

    def test_only_a_request_without_an_answer_is_sent_again(self):
        calls = Counter()

        def flaky(body):
            calls["all"] += 1
            if calls["all"] == 1:
                raise openai_run.live.TransportError("event 1: http_503")
            return reply(body)

        self.fill(ask=flaky)
        self.assertEqual(calls["all"], 69)
        failed = openai_run.live.load(self.out, "failed", SOL, "26", "rehearsal")
        self.assertEqual([f["status"] for f in failed], ["http_503"])

    def test_the_cap_and_another_model_stop_the_run(self):
        def capped(body):
            raise openai_run.live.BudgetError("campaign cap reached")

        with self.assertRaisesRegex(openai_run.live.Stopped, "cap"):
            self.fill(ask=capped)
        with self.assertRaisesRegex(openai_run.live.Stopped, "another model"):
            self.fill(ask=lambda b: reply(b, model="gpt-6-luna"))
        self.assertFalse(openai_run.rows(self.out, SOL, "rehearsal"))

    def test_the_main_rows_need_a_rehearsal_by_the_same_instrument(self):
        never = mock.Mock(side_effect=AssertionError("asked"))
        with self.assertRaisesRegex(openai_run.live.Stopped, "rehearsal"):
            self.fill("main", never)
        self.fill()
        with mock.patch.object(openai_run, "instrument", return_value={"x.py": "x"}):
            with self.assertRaisesRegex(openai_run.live.Stopped, "rehearsal"):
                self.fill("main", never)
            with self.assertRaisesRegex(openai_run.live.Stopped, "instrument"):
                self.fill("rehearsal", never)

    def test_the_instrument_covers_every_file_that_shapes_a_row(self):
        self.assertLessEqual(
            {
                "tools/assurance-origin-record/chores.py",
                "tools/assurance-origin-record/record.py",
                "tools/assurance-origin-record/openai_run.py",
                "tools/assurance-origin-ended/families.py",
                "tools/assurance-origin-ended/ended.py",
                "tools/assurance-origin-ended/hosted.py",
                "tools/assurance-origin-live/tasks.py",
                "tools/assurance-origin-live/study.py",
                "tools/assurance-openai-live/capture.py",
                "tools/assurance-openai-live/parts.py",
                "tools/assurance-continuity/openai_transport.py",
            },
            set(openai_run.instrument()),
        )


if __name__ == "__main__":
    unittest.main()
