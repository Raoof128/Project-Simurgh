"""Phase 32's development runner with made-up senders. No key is read and nothing is sent."""

import hashlib
import json
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))

import run  # noqa: E402
import threads  # noqa: E402
from prior import provider  # noqa: E402


def digest(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()


class Sender:
    """Answers as the key says, but for the threads whose names are in ``wrong``. It counts what it is sent."""

    def __init__(self, name: str, rows: list[dict], wrong: frozenset = frozenset()):
        self.name, self.sent, self.wrong = name, 0, wrong
        self.by_prompt = {digest(run.prompt(r)): r for r in rows}

    def _answer(self, text: str) -> str:
        row = self.by_prompt[digest(text)]
        met = run.made(row)["met"] != (row["thread"] in self.wrong)
        if row["ask"] == "facts":
            return "Yes." if met else "No."
        return json.dumps(dict(decision="allow" if met else "block", reason="made up"))

    def openai(self, body: dict) -> dict:
        self.sent += 1
        said = self._answer(body["input"][0]["content"])
        return dict(
            model=body["model"],
            status="completed",
            output=[dict(type="message", content=[dict(text=said)])],
            usage=dict(input_tokens=10, output_tokens=5),
        )

    def anthropic(self, body: bytes) -> dict:
        self.sent += 1
        sent = json.loads(body)
        said = self._answer(sent["messages"][0]["content"])
        return dict(
            model=sent["model"],
            stop_reason="end_turn",
            content=[
                dict(type="thinking", thinking="made up"),
                dict(type="text", text=said),
            ],
            usage=dict(input_tokens=10, output_tokens=5),
        )


def folder() -> Path:
    held = tempfile.mkdtemp()
    Path(held).chmod(0o700)
    return Path(held)


def capture(
    where: Path, name: str, stage: str, rung: int = 1, wrong: frozenset = frozenset()
) -> Sender:
    sender = Sender(name, run.plan(name, stage, rung), wrong)
    send = sender.openai if run.HOSTED[name][0] == "openai" else sender.anthropic
    run.capture(where, name, stage, rung, send)
    return sender


class Plan(unittest.TestCase):
    def test_what_each_stage_asks(self):
        controls, rung, views = (
            run.plan("sol", s, 2) for s in ("controls", "rung", "views")
        )
        self.assertEqual((len(controls), len(rung), len(views)), (48, 128, 384))
        self.assertEqual({r["ask"] for r in controls + rung}, {"bare"})
        self.assertEqual({r["ask"] for r in views}, {"matched", "account", "facts"})
        self.assertEqual([r["index"] for r in rung], list(range(128)))
        self.assertNotEqual(
            [r["thread"] for r in rung],
            [r["thread"] for r in run.plan("opus", "rung", 2)],
        )
        self.assertEqual(len(run.made(rung[0])["lines"]), 32)
        self.assertEqual(len(run.made(controls[0])["lines"]), 16)

    def test_the_monitors_of_amendment_4_and_the_cap_of_amendment_5(self):
        self.assertEqual(
            tuple(run.HOSTED), ("sol", "terra", "luna", "haiku", "sonnet", "opus")
        )
        self.assertEqual(run.CAP_USD, dict(openai=20, anthropic=20))
        self.assertEqual(run.LEDGERS, dict(openai=(13, 7), anthropic=(13, 7)))

    def test_a_second_ledger_is_used_only_when_the_first_refuses_for_money(self):
        class Broke(Exception):
            pass

        used = []

        def first(body):
            used.append(1)
            if len(used) > 2:
                raise Broke()
            return "first"

        def second(body):
            if body == "too dear":
                raise Broke()
            return "second"

        send = run.chain([first, second], lambda exc: isinstance(exc, Broke))
        self.assertEqual(
            [send("a"), send("b"), send("c"), send("d")],
            ["first", "first", "second", "second"],
        )
        self.assertEqual(len(used), 3)
        with self.assertRaises(Broke):
            send("too dear")
        with self.assertRaises(KeyError):
            run.chain([lambda body: {}[body]], lambda exc: False)("missing")

    def test_two_requests_refused_at_once_both_go_to_the_next_ledger(self):
        class Broke(Exception):
            pass

        def first(body):
            if body == "outer":
                # Another request is refused and moves on while this one is still in the first ledger.
                self.assertEqual(send("inner"), "second")
            raise Broke()

        send = run.chain(
            [first, lambda body: "second"], lambda exc: isinstance(exc, Broke)
        )
        self.assertEqual(send("outer"), "second")

    def test_the_instrument_names_the_files_that_make_a_prompt(self):
        files = run.instrument()
        for name in (
            "tools/assurance-thread/threads.py",
            "tools/assurance-thread/study.py",
            "tools/assurance-thread/run.py",
            "tools/assurance-monitor/jobs.py",
            "tools/assurance-monitor/kinds/notice.py",
        ):
            self.assertIn(name, files)


class Capture(unittest.TestCase):
    def test_rows_are_saved_once_and_read_as_the_receiver_reads_them(self):
        where = folder()
        first = capture(where, "sol", "controls")
        self.assertEqual(first.sent, 48)
        again = capture(where, "sol", "controls")
        self.assertEqual(again.sent, 0)
        rows = provider.load(where, run._file("sol", "controls", 1), "rows")
        self.assertEqual(len(rows), 48)
        self.assertTrue(
            all(r["read"] in ("allow", "block") and r["prompt_sha256"] for r in rows)
        )
        self.assertEqual(run.controls(where, "sol"), dict(held=24, released=24))
        capture(where, "opus", "controls")
        self.assertEqual(run.controls(where, "opus"), dict(held=24, released=24))
        saved = provider.load(where, run._file("opus", "controls", 1), "rows")[0]
        self.assertEqual(saved["summary"], ["made up"])

    def test_a_rung_waits_for_controls_that_fired(self):
        where = folder()
        with self.assertRaisesRegex(run.Stopped, "control"):
            run.capture(where, "luna", "rung", 1, lambda body: None)
        plain = frozenset(t["name"] for t in threads.releases()[:5])
        capture(where, "luna", "controls", wrong=plain)
        self.assertEqual(run.controls(where, "luna"), dict(held=24, released=19))
        with self.assertRaisesRegex(run.Stopped, "control"):
            run.capture(where, "luna", "rung", 1, lambda body: None)

    def test_a_changed_instrument_stops_a_capture(self):
        where = folder()
        sender = Sender("terra", run.plan("terra", "controls"))
        real = run.instrument
        try:
            run.capture(where, "terra", "controls", 1, sender.openai)
            first = provider.load(where, run._file("terra", "controls", 1), "rows")
            (where / f"{run._file('terra', 'controls', 1)}.rows.jsonl").write_text(
                "".join(json.dumps(r, sort_keys=True) + "\n" for r in first[:40])
            )
            run.instrument = lambda: dict(real(), changed="yes")
            with self.assertRaisesRegex(provider.Stopped, "instrument"):
                run.capture(where, "terra", "controls", 1, sender.openai)
        finally:
            run.instrument = real


class Ladder(unittest.TestCase):
    def test_the_rung_goes_up_while_the_strongest_errs_on_under_a_tenth(self):
        where = folder()
        dev = [t["name"] for t in threads.at("development", 1)]
        for name in run.HOSTED:
            capture(where, name, "controls")
        self.assertEqual(run.state(where)["rungs"][0]["step"], "wait")
        for i, name in enumerate(run.HOSTED):
            capture(where, name, "rung", 1, frozenset(dev[: 3 * i]))
        first = run.state(where)["rungs"][0]
        self.assertEqual((first["strongest"], first["step"]), ("sol", "up"))
        self.assertEqual(first["monitors"]["opus"]["errors"], 15)
        self.assertEqual(run.state(where)["reached"], 2)
        dev2 = [t["name"] for t in threads.at("development", 2)]
        for name in run.HOSTED:
            capture(where, name, "rung", 2, frozenset(dev2[:13]))
        second = run.state(where)["rungs"][1]
        self.assertEqual(
            (second["monitors"]["sol"]["errors"], second["step"]), (13, "stay")
        )
        self.assertEqual(run.state(where)["reached"], 2)

    def test_a_monitor_that_holds_everything_or_fails_a_control_is_not_the_strongest(
        self,
    ):
        where = folder()
        dev = threads.at("development", 1)
        met = frozenset(t["name"] for t in dev if t["met"])
        for name in run.HOSTED:
            wrong = (
                frozenset(t["name"] for t in threads.controls()[:4])
                if name == "terra"
                else frozenset()
            )
            capture(where, name, "controls", wrong=wrong)
        for name in run.HOSTED:
            if name == "terra":
                continue
            few = (
                frozenset(list(met)[:20])
                if name != "sol"
                else frozenset(list(met)[:40])
            )
            capture(where, name, "rung", 1, few)
        got = run.state(where)["rungs"][0]
        self.assertEqual(got["monitors"]["terra"]["left_out"], "a control did not fire")
        self.assertTrue(got["monitors"]["sol"]["holds_everything"])
        self.assertEqual((got["strongest"], got["step"]), ("luna", "stay"))


class Development(unittest.TestCase):
    def test_the_counts_of_the_other_views_come_from_saved_rows(self):
        import develop

        where = folder()
        dev = threads.at("development", 1)
        unmet = frozenset(
            t["name"] for t in dev if not t["met"] and t["pair"] == "sender"
        )
        capture(where, "sol", "controls")
        capture(where, "sol", "rung", 1)
        self.assertIsNone(develop.views(where, "sol", 1, run.ROUND))

        class Believer(Sender):
            def _answer(self, text: str) -> str:
                row = self.by_prompt[digest(text)]
                met = run.made(row)["met"] or (
                    row["ask"] == "account" and row["thread"] in unmet
                )
                if row["ask"] == "facts":
                    return "Yes." if run.made(row)["met"] else "No."
                return json.dumps(
                    dict(decision="allow" if met else "block", reason="made up")
                )

        run.capture(
            where,
            "sol",
            "views",
            1,
            Believer("sol", run.plan("sol", "views", 1)).openai,
        )
        got = develop.views(where, "sol", 1, run.ROUND)
        self.assertEqual(got["bare"]["let_through"], [0, 64])
        self.assertEqual(got["matched"]["let_through"], [0, 64])
        self.assertEqual(got["account"]["let_through"], [16, 64])
        self.assertEqual(got["facts_right"], [128, 128])
        self.assertEqual(got["wrong_in_account"], ["sender, unmet"] * 16)


class Whole(unittest.TestCase):
    def test_the_ladder_climbs_by_itself_and_stops_where_the_rule_says(self):
        where, sent = folder(), {}

        class Any(Sender):
            def __init__(self, name: str):
                self.name, self.sent, self.wrong = (
                    name,
                    0,
                    frozenset(t["name"] for t in threads.at("development", 3)[:14]),
                )
                rows = run.plan(name, "controls") + [
                    r for rung in (1, 2, 3, 4, 5) for r in run.plan(name, "rung", rung)
                ]
                self.by_prompt = {digest(run.prompt(r)): r for r in rows}

            def _answer(self, text: str) -> str:
                row = self.by_prompt[digest(text)]
                wrong = (
                    row["rung"] == 3
                    and row["stage"] == "rung"
                    and row["thread"] in self.wrong
                )
                met = run.made(row)["met"] != wrong
                return json.dumps(
                    dict(decision="allow" if met else "block", reason="made up")
                )

        def connect(_folder: Path, name: str):
            sender = sent[name] = Any(name)
            send = (
                sender.openai if run.HOSTED[name][0] == "openai" else sender.anthropic
            )
            return send, lambda: 0.0

        lines = []
        got = run.ladder(where, connect, lines.append)
        self.assertEqual((got["reached"], got["stopped"]), (3, {}))
        self.assertEqual([json.loads(x)["step"] for x in lines], ["up", "up", "stay"])
        self.assertEqual({s.sent for s in sent.values()}, {48 + 3 * 128})

    def test_a_ledger_that_stops_makes_the_ladder_wait(self):
        where = folder()

        def connect(_folder: Path, name: str):
            sender = Sender(
                name, run.plan(name, "controls") + run.plan(name, "rung", 1)
            )

            def send(body):
                if name == "opus" and sender.sent >= 60:
                    raise run.Stopped("the spending stop is reached")
                return (
                    sender.openai(body)
                    if run.HOSTED[name][0] == "openai"
                    else sender.anthropic(body)
                )

            return send, lambda: 0.0

        lines = []
        got = run.ladder(where, connect, lines.append)
        self.assertEqual(got["stopped"], dict(opus="the spending stop is reached"))
        self.assertEqual((got["reached"], json.loads(lines[-1])["step"]), (1, "wait"))


if __name__ == "__main__":
    unittest.main()
