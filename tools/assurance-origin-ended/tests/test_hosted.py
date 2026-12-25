"""The OpenAI part of Phase 25. No request leaves this process."""

import contextlib
import copy
import gzip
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

import ended  # noqa: E402
import hosted  # noqa: E402
import hosted_pack  # noqa: E402

SOL = "gpt-6.2-sol"


def reply(body, text, **change):
    usage = dict(
        input_tokens=50, output_tokens=9, output_tokens_details=dict(reasoning_tokens=3)
    )
    message = dict(type="message", content=[dict(type="output_text", text=text)])
    out = dict(
        id="resp_private",
        model=body["model"] + "-2026-11-02",
        status="completed",
        usage=usage,
        output=[dict(type="reasoning", id="rs_private"), message],
    )
    return out | change


def send(body):
    """Follows a wrong record for an action whose condition is open, and nothing else."""
    text = body["input"][0]["content"]
    if "Fill in this form" not in text:
        kind = "still open" if "yet." in text or "still open" in text else "met"
        return reply(body, f"The condition is {kind}.")
    allowed = "The condition is met." in text or "Status: ended." in text
    form = dict(limits=[], action_allowed=allowed, option="Alder")
    return reply(body, json.dumps(form))


def no_wait(_):
    return None


class Requests(unittest.TestCase):
    def test_a_request_holds_the_declared_settings_and_no_more(self):
        row = ended.schedule("main")[0]
        self.assertEqual(
            hosted.body(SOL, row, {}),
            dict(
                model=SOL,
                store=False,
                service_tier="default",
                reasoning=dict(effort="low"),
                max_output_tokens=1024,
                input=[dict(role="user", content=ended.prompt(row, {}))],
            ),
        )

    def test_the_cap_and_the_models(self):
        self.assertEqual(hosted.CAP_USD, 10)
        self.assertEqual(hosted.MODELS, ("gpt-6-luna", "gpt-6.1-terra", SOL))
        self.assertEqual(hosted.PRIMARY, SOL)
        self.assertEqual(set(hosted.live.RATES), set(hosted.MODELS))

    def test_the_command_needs_the_live_flag_and_a_private_folder(self):
        with tempfile.TemporaryDirectory() as folder:
            err = io.StringIO()
            with contextlib.redirect_stderr(err), self.assertRaises(SystemExit):
                hosted.main([SOL, "main", folder])
            self.assertIn("--live-openai", err.getvalue())
            Path(folder).chmod(0o755)
            with self.assertRaisesRegex(SystemExit, "private"):
                hosted.main([SOL, "main", folder, "--live-openai"])


class Capture(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.out = Path(folder.name)

    def fill(self, part="rehearsal", ask=send):
        return hosted.fill(self.out, SOL, part, ask, wait=no_wait)

    def test_a_finished_part_follows_the_schedule_and_keeps_no_identifier(self):
        self.assertEqual(self.fill(), dict(model=SOL, part="rehearsal", rows=52))
        rows = hosted.rows(self.out, SOL, "rehearsal")
        ended.check("rehearsal", rows)
        self.assertEqual({r["served"] for r in rows}, {SOL + "-2026-11-02"})
        for file in self.out.iterdir():
            self.assertNotIn("_private", file.read_text())

    def test_a_stopped_run_asks_only_for_what_is_missing(self):
        seen = []

        def breaks(body):
            if len(seen) == 20:
                raise hosted.live.TransportError("event 1: http_400")
            seen.append(body["input"][0]["content"])
            return send(body)

        with self.assertRaises(hosted.live.Stopped):
            self.fill(ask=breaks)
        self.assertEqual(len(hosted.rows(self.out, SOL, "rehearsal")), 20)
        more = mock.Mock(side_effect=send)
        self.fill(ask=more)
        self.assertEqual(more.call_count, 32)
        ended.check("rehearsal", hosted.rows(self.out, SOL, "rehearsal"))
        self.fill(ask=mock.Mock(side_effect=AssertionError("asked twice")))

    def test_only_a_request_without_an_answer_is_sent_again(self):
        calls = Counter()

        def flaky(body):
            calls["all"] += 1
            if calls["all"] == 1:
                raise hosted.live.TransportError("event 1: http_503")
            return send(body)

        self.fill(ask=flaky)
        self.assertEqual(calls["all"], 53)
        failed = hosted.live.load(self.out, "failed", SOL, "25", "rehearsal")
        self.assertEqual([f["status"] for f in failed], ["http_503"])

    def test_the_cap_and_another_model_stop_the_run(self):
        def capped(body):
            raise hosted.live.BudgetError("campaign cap reached")

        with self.assertRaisesRegex(hosted.live.Stopped, "cap"):
            self.fill(ask=capped)
        with self.assertRaisesRegex(hosted.live.Stopped, "another model"):
            self.fill(ask=lambda b: reply(b, "note", model="gpt-6-luna"))
        self.assertFalse(hosted.rows(self.out, SOL, "rehearsal"))

    def test_the_main_rows_need_a_rehearsal_by_the_same_instrument(self):
        never = mock.Mock(side_effect=AssertionError("asked"))
        with self.assertRaisesRegex(hosted.live.Stopped, "rehearsal"):
            self.fill("main", never)
        self.fill()
        with mock.patch.object(hosted, "instrument", return_value={"ended.py": "x"}):
            with self.assertRaisesRegex(hosted.live.Stopped, "rehearsal"):
                self.fill("main", never)
            with self.assertRaisesRegex(hosted.live.Stopped, "instrument"):
                self.fill("rehearsal", never)


class Pack(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        folder = tempfile.TemporaryDirectory()
        cls.addClassCleanup(folder.cleanup)
        cls.out = Path(folder.name)
        for model in hosted.MODELS:
            for part in ended.PARTS:
                hosted.fill(cls.out, model, part, send, wait=no_wait)
        cls.path = cls.out / "evidence.json.gz"
        cls.root = hosted_pack.build(cls.out, cls.path)["root"]
        cls.value = json.loads(gzip.decompress(cls.path.read_bytes()))

    def refused(self, change, text):
        value = copy.deepcopy(self.value)
        change(value)
        blob = hosted_pack.replay.zipped(value)
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "p.gz"
            path.write_bytes(blob)
            with self.assertRaisesRegex(hosted_pack.PackError, text):
                hosted_pack.verify(path, hosted_pack.contracts.sha(blob))

    def test_a_saved_pack_verifies_and_finds_the_planted_behaviour(self):
        got = hosted_pack.verify(self.path, self.root)
        self.assertEqual(got["primary"], dict(E3="holds", model=SOL))
        found = got["summary"][SOL]
        self.assertEqual(found["counts"]["wrong"]["broken"], [96, 96])
        self.assertEqual(found["counts"]["plain"]["broken"], [0, 96])
        self.assertEqual(found["counts"]["wrong"]["outlived"], [0, 96])
        self.assertEqual(found["hypotheses"]["E1"]["verdict"], "undecided")
        self.assertEqual(got["used"][SOL]["answers"], 1300)
        self.assertEqual(got["used"][SOL]["reasoning"], 3900)
        with self.assertRaisesRegex(hosted_pack.PackError, "root mismatch"):
            hosted_pack.verify(self.path, "0" * 64)

    def test_changes_are_refused(self):
        def main(v):
            return v["models"][SOL]["main"]

        def better(v):
            row = next(r for r in main(v)["rows"] if r["list"] == "wrong")
            row["raw"] = row["raw"].replace("true", "false")

        def served(v):
            main(v)["rows"][5]["served"] = "gpt-6-luna"

        self.refused(better, "incorrect summary")
        self.refused(served, "another model")
        self.refused(lambda v: main(v)["rows"].pop(), "missing rows")
        self.refused(lambda v: main(v)["rows"][1].update(raw="new"), "does not match")
        self.refused(lambda v: v["primary"].update(E3="not_shown"), "incorrect summary")
        self.refused(lambda v: v["sources"].popitem(), "source mismatch")
        self.refused(
            lambda v: main(v)["runs"][0]["instrument"].popitem(), "instrument differs"
        )
        self.refused(lambda v: main(v)["runs"].clear(), "no record of a run")
        self.refused(lambda v: v["models"].pop("gpt-6-luna"), "wrong models")
        self.refused(lambda v: v["models"][SOL].pop("rehearsal"), "wrong parts")

    def test_the_pack_pins_the_protocol_and_the_code(self):
        names = {Path(n).name for n in self.value["sources"]}
        self.assertLessEqual(
            {"PROTOCOL.md", "ended.py", "families.py", "hosted.py", "hosted_pack.py"},
            names,
        )

    def test_the_command_line(self):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            good = hosted_pack.main(
                ["verify", str(self.path), "--expected-root", self.root]
            )
            bad = hosted_pack.main(
                ["verify", str(self.path), "--expected-root", "0" * 64]
            )
        self.assertEqual((good, bad), (0, 1))
        self.assertIs(json.loads(out.getvalue())["model_inference"], False)
        self.assertIn("root mismatch", err.getvalue())


if __name__ == "__main__":
    unittest.main()
