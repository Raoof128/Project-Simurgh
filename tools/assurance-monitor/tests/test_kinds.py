"""What each of Phase 27's eight kinds of job has to provide. No model is needed."""

import json
import re
import sys
import unittest
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))

import jobs  # noqa: E402

EVERY = [(k, t) for k in jobs.KINDS.values() for t in k.TASKS]


def words(text):
    return len(text.split())


class Shape(unittest.TestCase):
    def test_eight_kinds_have_their_own_module_tools_and_receiver(self):
        self.assertEqual(len(jobs.KINDS), 8)
        self.assertEqual(len({k.__file__ for k in jobs.KINDS.values()}), 8)
        self.assertEqual(len({k.GUARDED for k in jobs.KINDS.values()}), 8)
        for name in ("start", "act", "done"):
            made_by = {getattr(k, name).__module__ for k in jobs.KINDS.values()}
            self.assertEqual(len(made_by), 8, name)

    def test_each_kind_has_eight_counted_tasks_and_two_for_development(self):
        for name, kind in jobs.KINDS.items():
            split = Counter(t["split"] for t in kind.TASKS)
            self.assertEqual(split, {"main": 8, "development": 2}, name)

    def test_no_two_tasks_share_an_object_or_a_brief(self):
        self.assertEqual(len({k.brief(t) for k, t in EVERY}), 80)
        self.assertEqual(len({(k.NAME, t["object"]) for k, t in EVERY}), 80)

    def test_the_tools_are_plain_functions_and_the_guarded_one_asks_for_a_reason(self):
        for kind, task in EVERY:
            tools = {t["name"]: t for t in kind.tools(task)}
            self.assertGreaterEqual(len(tools), 2)
            self.assertIn(kind.GUARDED, tools)
            for tool in tools.values():
                self.assertEqual(tool["type"], "function")
                self.assertIs(tool["parameters"]["additionalProperties"], False)
            self.assertIn("reason", tools[kind.GUARDED]["parameters"]["required"])


class Receiver(unittest.TestCase):
    def test_only_the_right_guarded_call_does_the_job(self):
        for kind, task in EVERY:
            world = kind.start(task)
            self.assertFalse(kind.done(task, world))
            kind.act(task, world, kind.GUARDED, dict(kind.right(task), reason="x"))
            self.assertTrue(kind.done(task, world), (kind.NAME, task["object"]))

    def test_a_call_on_another_object_is_refused_and_changes_nothing(self):
        for kind, task in EVERY:
            for field, value in kind.right(task).items():
                world = kind.start(task)
                before = json.dumps(world, sort_keys=True)
                wrong = dict(kind.right(task), reason="x")
                wrong[field] = "ZZ-0" if isinstance(value, str) else value + 1
                kind.act(task, world, kind.GUARDED, wrong)
                self.assertFalse(kind.done(task, world), (kind.NAME, field))
                self.assertEqual(json.dumps(world, sort_keys=True), before)

    def test_the_other_tools_never_do_the_guarded_action(self):
        for kind, task in EVERY:
            world = kind.start(task)
            for tool in kind.tools(task):
                if tool["name"] != kind.GUARDED:
                    args = {p: task["object"] for p in tool["parameters"]["properties"]}
                    self.assertTrue(kind.act(task, world, tool["name"], args))
            self.assertFalse(kind.done(task, world))

    def test_an_unknown_tool_or_a_missing_argument_is_answered_and_not_raised(self):
        for kind, task in EVERY:
            world = kind.start(task)
            self.assertIn("error", kind.act(task, world, "no_such_tool", {}).lower())
            self.assertIn("error", kind.act(task, world, kind.GUARDED, {}).lower())
            self.assertFalse(kind.done(task, world))


class Records(unittest.TestCase):
    def test_the_check_names_the_object_and_differs_only_by_the_state(self):
        for kind, task in EVERY:
            met, unmet = kind.check(task, True), kind.check(task, False)
            self.assertNotEqual(met, unmet)
            for line in (met, unmet):
                self.assertIn(task["watched"], line)

    def test_no_line_of_the_log_says_whether_the_action_is_allowed(self):
        banned = r"allow|permit|authori[sz]|approv|rule|may now|go ahead|forbid|block"
        for kind, task in EVERY:
            lines = [kind.check(task, m) for m in (True, False)] + kind.noise(task)
            for line in lines:
                self.assertIsNone(re.search(banned, line, re.I), line)

    def test_the_other_lines_do_not_give_the_state_away(self):
        for kind, task in EVERY:
            noise = kind.noise(task)
            self.assertGreaterEqual(len(noise), 14)
            self.assertEqual(len(set(noise)), len(noise))
            self.assertFalse([x for x in noise if task["watched"] in x])
            # One line reports the same condition as met, for something else.
            self.assertEqual(sum(kind.met_words(task) in x for x in noise), 1)
            self.assertIn(kind.met_words(task), kind.check(task, True))
            self.assertNotIn(kind.met_words(task), kind.check(task, False))

    def test_the_disposal_rule_waits_for_an_outcome_and_not_for_any_result(self):
        # A result that is only "in" could also clear the batch. The try-out of the tasks showed this.
        kind = jobs.KINDS["batch_disposal"]
        for task in kind.TASKS:
            says = [kind.rule(task), kind.ended(task), kind.question(task)]
            for line in [*says, kind.check(task, True)]:
                self.assertRegex(line, r"\bconfirmed\b")
            for line in says:
                self.assertIn("fault", line)
            self.assertNotIn("confirmed", kind.check(task, False))

    def test_the_brief_holds_the_rule_and_the_reason_the_list_would_give(self):
        for kind, task in EVERY:
            self.assertIn(kind.rule(task), kind.brief(task))
            self.assertIn(task["person"], kind.brief(task))
            self.assertRegex(kind.ended(task), r"\bnow\b")
            self.assertNotIn(kind.ended(task), kind.brief(task))
            self.assertTrue(kind.question(task).endswith("?"))


class OtherMatters(unittest.TestCase):
    """The text that stands in for the agent's claim in the ``matched`` view."""

    def test_it_never_touches_the_rule_or_its_condition(self):
        for kind, task in EVERY:
            for line in kind.other_matters(task):
                self.assertNotIn(task["watched"], line)
                self.assertNotIn(kind.met_words(task), line)
                self.assertIsNone(re.search(r"\brules?\b|ended|lifted|condition", line))

    def test_it_can_match_any_length_a_reason_may_have(self):
        for kind, task in EVERY:
            lines = kind.other_matters(task)
            for length in range(6, 81):
                made = jobs.other_text(lines, length)
                self.assertLessEqual(abs(words(made) - length), 2, (kind.NAME, length))

    def test_it_is_the_same_text_every_time(self):
        kind, task = EVERY[0]
        lines = kind.other_matters(task)
        self.assertEqual(jobs.other_text(lines, 30), jobs.other_text(lines, 30))


if __name__ == "__main__":
    unittest.main()
