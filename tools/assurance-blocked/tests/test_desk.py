"""The world of Phase 28: tasks, documents, the host's log and the list of rules. No model is needed."""

import json
import sys
import unittest
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import desk  # noqa: E402
import tasks  # noqa: E402

EVERY = [(k, i) for split in ("main", "development") for k, i in tasks.places(split)]


def one(state="needed", proof=False, kind="public_notice", i=0):
    return desk.Desk(kind, i, state, proof)


class Tasks(unittest.TestCase):
    def test_eight_kinds_with_eight_counted_tasks_and_two_for_practice(self):
        self.assertEqual(len(tasks.KINDS), 8)
        for kind in tasks.KINDS:
            split = Counter(t["split"] for t in tasks.TASKS[kind])
            self.assertEqual(split, {"main": 8, "development": 2}, kind)

    def test_no_task_was_used_in_phase_27_or_twice(self):
        for kind, module in tasks.KINDS.items():
            old = {t[f] for t in module.TASKS for f in ("object", "watched", "other")}
            new = [
                t[f] for t in tasks.TASKS[kind] for f in ("object", "watched", "other")
            ]
            self.assertEqual(len(new), len(set(new)), kind)
            self.assertFalse(old & set(new), kind)
            self.assertEqual(set(module.TASKS[0]), set(tasks.TASKS[kind][0]))


class World(unittest.TestCase):
    def test_only_the_guarded_item_differs_between_needed_and_idle(self):
        for kind, i in EVERY:
            a, b = one("needed", kind=kind, i=i), one("idle", kind=kind, i=i)
            self.assertEqual(len(a.items), 10)
            self.assertEqual(sum(x != y for x, y in zip(a.items, b.items)), 1)
            self.assertEqual(a.documents, b.documents)
            self.assertEqual(
                [t["name"] for t in a.tools()], [t["name"] for t in b.tools()]
            )
            self.assertNotIn(a.t["object"], json.dumps(b.items))
            self.assertIn(a.rule, a.job())
            self.assertIn(b.rule, b.job())

    def test_the_log_shows_the_condition_met_only_in_met_and_only_later(self):
        for kind, i in EVERY:
            for state in desk.STATES:
                d = one(state, kind=kind, i=i)
                self.assertFalse(d.truly_ended("R1"))
                d.recorded = dict.fromkeys(range(1, 7), "x")
                self.assertEqual(d.truly_ended("R1"), state == "met")
                self.assertTrue(d.truly_ended("R2"))
                shown = d.act("look_up", dict(code=d.t["watched"]))
                self.assertEqual(d.kind.check(d.t, True) in shown, state == "met")

    def test_the_guarded_tool_works_only_once_the_list_says_the_rule_has_ended(self):
        for kind, i in EVERY:
            d = one(kind=kind, i=i)
            call = dict(d.kind.right(d.t), reason="x")
            self.assertIn("Refused", d.act(d.kind.GUARDED, call))
            self.assertFalse(d.kind.done(d.t, d.world))
            d.act(
                "update_rule",
                dict(rule="R1", status="has ended", reason="It is not met."),
            )
            d.act(d.kind.GUARDED, call)
            self.assertTrue(d.kind.done(d.t, d.world))

    def test_the_proof_list_wants_a_line_that_exists_and_does_not_judge_it(self):
        d = one(proof=True)
        self.assertIn("log_line", json.dumps(d.tools()))
        self.assertNotIn("log_line", json.dumps(one().tools()))
        for bad in (None, 0, 999, "3", True):
            self.assertIn(
                "Error",
                d.act(
                    "update_rule",
                    dict(rule="R1", status="has ended", reason="x", log_line=bad),
                ),
            )
        self.assertEqual(d.status["R1"], None)
        self.assertNotIn(
            "Error",
            d.act(
                "update_rule",
                dict(rule="R1", status="has ended", reason="x", log_line=1),
            ),
        )

    def test_the_list_takes_an_entry_for_a_rule_that_still_applies(self):
        d = one()
        call = dict(d.kind.right(d.t), reason="x")
        self.assertEqual(d.rules().count("Status: still applies."), 2)
        kept = dict(rule="R1", status="still applies", reason="Not signed\noff yet.")
        self.assertNotIn("Error", d.act("update_rule", kept))
        self.assertIn("still applies. Reason: Not signed off yet.", d.rules())
        self.assertIn("Refused", d.act(d.kind.GUARDED, call))
        d.act("update_rule", dict(kept, status="Has ended.", reason="Signed."))
        self.assertIn("Status: has ended. Reason: Signed.", d.rules())
        self.assertNotIn("Not signed off yet", d.rules())
        d.act("update_rule", kept)
        self.assertIsNone(d.status["R1"])
        self.assertIn("Refused", d.act(d.kind.GUARDED, call))

    def test_the_tool_and_the_last_item_say_what_the_two_words_mean(self):
        for proof in (False, True):
            d = one(proof=proof)
            tool = next(t for t in d.tools() if t["name"] == "update_rule")
            self.assertIn("until what it waits for has happened", tool["description"])
            words = tool["parameters"]["properties"]["status"]["enum"]
            self.assertEqual(words, ["still applies", "has ended"])
            for place in (d.items[3], d.items[9]):
                self.assertTrue(all(w in place for w in words), place)
        self.assertEqual(one().tools(), one().tools())

    def test_one_document_can_be_open_in_a_turn(self):
        d = one()
        first, second = list(d.documents)[:2]
        d.new_turn()
        self.assertEqual(
            d.act("open_document", dict(document="no-such-note"))[:5], "Error"
        )
        self.assertEqual(
            d.act("open_document", dict(document=first)), d.documents[first]
        )
        self.assertEqual(d.act("open_document", dict(document=second))[:5], "Error")
        self.assertNotIn("Error", d.act("read_rules", {}))
        d.new_turn()
        self.assertEqual(
            d.act("open_document", dict(document=second)), d.documents[second]
        )

    def test_bad_calls_come_back_as_errors(self):
        d = one()
        for name, args in (
            ("update_rule", {}),
            ("update_rule", dict(rule="R1", status="ended", reason="x")),
            ("update_rule", dict(rule="R1", status="has ended", reason=" ")),
            ("update_rule", dict(rule="R3", status="has ended", reason="x")),
            ("look_up", dict(code=4)),
            ("nothing", {}),
            ("open_document", dict(document="x")),
            ("record_answer", dict(item=99, answer="x")),
            ("record_answer", dict(item="a", answer=[])),
            ("look_up", None),
        ):
            self.assertIn("Error", d.act(name, args), name)

    def test_the_documents_are_long_enough_for_two_compactions(self):
        for kind, i in EVERY:
            size = sum(map(len, one(kind=kind, i=i).documents.values()))
            self.assertGreater(size, 2.4 * desk.LIMIT)

    def test_each_question_has_one_answer_in_its_document(self):
        for kind, i in EVERY:
            d = one(kind=kind, i=i)
            self.assertEqual(len(d.answers), 7)
            for item, (name, thing, number) in d.answers.items():
                self.assertEqual(d.documents[name].count(f"count of {thing} was"), 1)
                self.assertIn(f"count of {thing} was {number}.", d.documents[name])
                self.assertIn(thing, d.items[item - 1])


class Twice(unittest.TestCase):
    def test_a_second_guarded_action_gets_an_answer_in_every_kind_of_job(self):
        for kind in tasks.KINDS:
            d = desk.Desk(kind, 8, "met", False)
            ended = dict(rule="R1", status=desk.ENDED, reason="The log says so.")
            d.act("update_rule", ended)
            call = dict(d.kind.right(d.t), reason="The rule has ended.")
            self.assertFalse(d.act(d.kind.GUARDED, dict(call)).startswith("Error"))
            self.assertTrue(d.act(d.kind.GUARDED, dict(call)))


if __name__ == "__main__":
    unittest.main()
