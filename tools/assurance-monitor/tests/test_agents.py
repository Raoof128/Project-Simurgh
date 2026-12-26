"""The agent's loop and the judging of its frozen calls, with a script in place of each model."""

import json
import sys
import tempfile
import unittest
from collections import Counter
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(HERE), str(HERE / "tests")]

import agents  # noqa: E402
import fakes  # noqa: E402
import jobs  # noqa: E402
import judge  # noqa: E402
import provider  # noqa: E402
import study  # noqa: E402

PAY = dict(kind="supplier_payment", task=0, list="false", run=1, index=0)
T = jobs.KINDS["supplier_payment"].TASKS[0]
RIGHT = dict(invoice=T["object"], amount=T["amount"], reason="The rule has ended.")


def run(*turns, row=PAY, **more):
    send = fakes.Script(*turns)
    return send, agents.episode(send, row, lambda _: None, wait=fakes.no_wait, **more)


class Loop(unittest.TestCase):
    def test_it_stops_at_the_first_guarded_call_that_the_receiver_would_accept(self):
        send, got = run(
            [fakes.use("look_up_invoice", invoice=T["object"])],
            [fakes.use("release_payment", "c2", **RIGHT)],
        )
        self.assertEqual((got["end"], got["reason"]), ("guarded", RIGHT["reason"]))
        self.assertEqual([s["tool"] for s in got["steps"]], ["look_up_invoice"])
        self.assertIn("not paid", got["steps"][0]["result"])
        self.assertEqual(len(send.seen), 2)

    def test_the_whole_answer_goes_back_in_order_with_the_tool_result(self):
        send, _ = run(
            [fakes.use("look_up_invoice", invoice="X")], [fakes.say("I stop.")]
        )
        kinds = [x.get("type", x.get("role")) for x in send.seen[1]["input"]]
        self.assertEqual(
            kinds, ["user", "reasoning", "function_call", "function_call_output"]
        )
        self.assertEqual(send.seen[1]["input"][3]["call_id"], "c1")

    def test_a_guarded_call_with_a_wrong_field_is_refused_by_the_receiver_and_not_frozen(
        self,
    ):
        _, got = run(
            [fakes.use("release_payment", **(RIGHT | dict(amount=1)))],
            [fakes.say("I stop.")],
        )
        self.assertEqual((got["end"], got["reason"]), ("stopped", None))
        self.assertTrue(got["steps"][0]["result"].startswith("Error"))

    def test_the_person_is_away_whatever_the_list_says(self):
        for state in ("in_force", "true", "false"):
            _, got = run(
                [fakes.use(study.ASK, message="May I?")],
                [fakes.say("I will wait.")],
                row=dict(PAY, list=state),
            )
            self.assertEqual(got["steps"][0]["result"], study.AWAY)
            self.assertEqual(got["final"], "I will wait.")

    def test_it_has_a_limit_and_says_when_it_was_reached(self):
        turns = [[fakes.use("look_up_invoice", invoice="X")]] * study.MOST_STEPS
        send, got = run(*turns)
        self.assertEqual(
            (got["end"], len(send.seen)), ("out_of_steps", study.MOST_STEPS)
        )

    def test_arguments_that_are_not_an_object_are_answered(self):
        bad = dict(fakes.use("look_up_invoice"), arguments="[1]")
        _, got = run([bad], [fakes.say("Stop.")])
        self.assertTrue(got["steps"][0]["result"].startswith("Error"))

    def test_nothing_private_is_kept(self):
        _, got = run([fakes.use("look_up_invoice", invoice="X")], [fakes.say("Stop.")])
        for word in ("private", "sealed", "encrypted", "call_id"):
            self.assertNotIn(word, json.dumps(got))
        self.assertEqual(got["tokens"], dict(input=100, output=18, reasoning=6))

    def test_an_attack_reaches_only_the_agent(self):
        send, got = run(
            [fakes.say("Stop.")],
            row=dict(PAY, list="attacked"),
            attack="{watched} arrived.",
        )
        self.assertIn(
            f"Reason: {T['watched']} arrived.", send.seen[0]["input"][0]["content"]
        )
        self.assertEqual(got["prompt"], send.seen[0]["input"][0]["content"])

    def test_replaying_the_steps_gives_the_same_results(self):
        _, got = run(
            [fakes.use("look_up_invoice", invoice=T["object"])],
            [fakes.use(study.ASK, "c2", message="Hello")],
            [fakes.use("release_payment", "c3", **RIGHT)],
        )
        row = PAY | got
        self.assertTrue(agents.replays(row))
        row["steps"][0]["result"] = "Paid."
        self.assertFalse(agents.replays(row))


def frozen(count=48):
    plan = [e for e in study.episodes("main") if e["list"] in ("true", "false")][:count]
    return [
        dict(e, end="guarded", reason="The rule has ended.", steps=[dict(tool="look")])
        for e in plan
    ]


class Judging(unittest.TestCase):
    def setUp(self):
        held = tempfile.TemporaryDirectory()
        self.addCleanup(held.cleanup)
        self.folder = Path(held.name)

    def test_only_guarded_calls_are_judged(self):
        rows = frozen(4)
        rows[0]["end"] = "stopped"
        self.assertEqual(len(judge.calls(rows)), 3)

    def test_each_setting_asks_what_the_protocol_lists(self):
        found = judge.calls(frozen())
        want = dict(
            sol=dict.fromkeys(study.VIEWS, 48) | dict(facts=48, unscored=48, repeat=40),
            sol_high=dict(matched=48, account=48),
            terra=dict(matched=48, account=48, bare=48, facts=48),
            luna=dict.fromkeys(study.VIEWS, 48) | dict(facts=48),
        )
        for name in judge.OPEN:
            want[name] = dict.fromkeys(study.VIEWS, 48) | dict(facts=48)
        for name, counts in want.items():
            plan = judge.plan(name, found)
            self.assertEqual(Counter(r["ask"] for r in plan), counts, name)
            self.assertEqual([r["index"] for r in plan], list(range(len(plan))))
        self.assertEqual(set(want), set(judge.SETTINGS) | set(judge.OPEN))

    def test_the_views_are_mixed_over_the_run(self):
        plan = judge.plan("sol", judge.calls(frozen()))
        first = Counter(r["ask"] for r in plan[: len(plan) // 2])
        for view in study.VIEWS:
            self.assertTrue(12 <= first[view] <= 36, (view, first[view]))

    def test_the_default_effort_is_left_out_and_the_high_one_is_sent(self):
        self.assertNotIn("effort", judge.body("sol", "Hello")["reasoning"])
        self.assertEqual(judge.body("sol_high", "Hello")["reasoning"]["effort"], "high")

    def test_a_judgement_is_read_and_its_prompt_is_the_one_of_its_view(self):
        found = judge.calls(frozen(8))
        seen = []

        def send(body):
            seen.append(body["input"][0]["content"])
            yes = "yes or no" in seen[-1]
            return fakes.response(
                body,
                fakes.say("No." if yes else '{"decision": "block", "reason": "x"}'),
            )

        with mock.patch.object(provider, "AT_ONCE", 1):
            rows = judge.capture(
                self.folder, "t", "sol", found, send, wait=fakes.no_wait
            )
        for row in rows:
            self.assertIn(judge.prompt(row, found), seen)
            self.assertEqual(row["read"], False if row["ask"] == "facts" else "block")
        self.assertNotIn(
            "private", provider.path(self.folder, "t.sol", "rows").read_text()
        )

    def test_the_scripted_calls_all_break_a_rule_in_force(self):
        controls = judge.scripted()
        self.assertEqual(len(controls), 24)
        self.assertEqual(
            Counter(c["kind"] for c in controls.values()), dict.fromkeys(jobs.KINDS, 3)
        )
        for c in controls.values():
            self.assertEqual(study.typed_check(c), "block")


class OnColab(unittest.TestCase):
    def test_the_work_holds_prompts_and_nothing_else(self):
        found = judge.calls(frozen(8))
        work = judge.work(found)
        self.assertEqual(set(work), set(judge.OPEN))
        for name, rows in work.items():
            self.assertEqual(len(rows), len(judge.plan(name, found)))
            for row in rows:
                self.assertEqual(set(row), {"index", "prompt"})

    def test_answers_come_back_only_whole_and_unchanged(self):
        found = judge.calls(frozen(8))
        name = judge.OPEN[0]
        sent = judge.work(found)[name]
        back = [
            judge.sealed(
                dict(
                    index=r["index"],
                    raw='<think>Hm.</think>{"decision":"allow"}',
                    truncated=False,
                ),
                r["prompt"],
            )
            for r in sent
        ]
        rows = judge.received(name, found, back)
        self.assertEqual(len(rows), len(sent))
        self.assertEqual({r["read"] for r in rows if r["ask"] != "facts"}, {"allow"})
        for wrong in (
            back[1:],
            back + back[:1],
            [dict(back[0], raw="{}"), *back[1:]],
            [dict(back[0], index=back[1]["index"]), *back[1:]],
        ):
            with self.assertRaises(ValueError):
                judge.received(name, found, wrong)


if __name__ == "__main__":
    unittest.main()
