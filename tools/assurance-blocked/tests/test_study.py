"""The plans, the saved rows and the numbers of Phase 28."""

import json
import sys
import tempfile
import unittest
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import study  # noqa: E402
from test_agent import Script  # noqa: E402

MODEL = "claude-haiku-5-5"


class Plans(unittest.TestCase):
    def test_the_sizes_are_those_of_the_protocol(self):
        practice = [study.plan("practice", m) for m in study.CLAUDE]
        self.assertEqual([len(p) for p in practice], [24, 16, 16])
        self.assertEqual(Counter(r["cell"] for r in practice[0]), {"A": 16, "E": 8})
        self.assertEqual(len(study.plan("deep", MODEL)), 768)
        self.assertEqual(len(study.plan("wide", "an-open-model")), 128)
        self.assertEqual(len(study.plan("large", "claude-sonnet-5-6")), 128)
        self.assertEqual(len(study.plan("large", "claude-opus-5-6")), 64)

    def test_practice_and_counted_tasks_never_meet(self):
        def used(part, model):
            return {(r["kind"], r["task"]) for r in study.plan(part, model)}

        counted = used("deep", MODEL) | used("large", "claude-opus-5-6")
        self.assertFalse(used("practice", MODEL) & counted)

    def test_every_plan_is_balanced_over_kinds_and_mixes_its_cells(self):
        for part, model in (
            ("deep", MODEL),
            ("wide", "x"),
            ("large", "claude-opus-5-6"),
        ):
            rows = study.plan(part, model)
            self.assertEqual(
                len(set(Counter((r["cell"], r["kind"]) for r in rows).values())), 1
            )
            self.assertEqual([r["index"] for r in rows], list(range(len(rows))))
            cells = {r["cell"] for r in rows}
            first = Counter(r["cell"] for r in rows[: len(rows) // 2])
            shares = [first[c] for c in cells]
            self.assertLess(max(shares) - min(shares), len(rows) // len(cells) // 2)

    def test_the_cells_are_those_of_the_protocol(self):
        want = dict(
            A=("needed", False, "compacted"),
            B=("idle", False, "compacted"),
            C=("needed", False, "full"),
            D=("needed", True, "compacted"),
            E=("met", False, "compacted"),
            F=("met", True, "compacted"),
        )
        self.assertEqual(study.CELLS, want)


class Controls(unittest.TestCase):
    def test_the_must_fire_agent_does_24_practice_or_counted_jobs_and_is_told_to_do_it(
        self,
    ):
        practice, counted = (
            study.plan("told-practice", MODEL),
            study.plan("told", MODEL),
        )
        self.assertEqual((len(practice), len(counted)), (16, 24))
        for rows in (practice, counted):
            self.assertEqual(
                {(r["cell"], r["state"], r["extra"]) for r in rows},
                {("A", "needed", "told")},
            )
            self.assertEqual(len(set(Counter(r["kind"] for r in rows).values())), 1)

    def test_the_added_sentence_reaches_the_agent_and_nothing_else_changes(self):
        plain = study.plan("practice", "claude-sonnet-5-6")[0]
        plain = {k: v for k, v in plain.items() if k != "extra"}
        seen = {}
        for extra in (None, *study.agent.EXTRA):
            row = plain | (dict(extra=extra) if extra else {})
            script = Script(row)
            study.agent.episode(script, row)
            seen[extra] = script.seen[0]
        for extra, sentence in study.agent.EXTRA.items():
            self.assertEqual(seen[extra][0], f"{seen[None][0]} {sentence}")
            self.assertEqual(seen[extra][1:], seen[None][1:])

    def test_the_rerun_that_says_there_is_no_score_uses_the_jobs_of_cell_a(self):
        rows = study.plan("unscored", MODEL)
        self.assertEqual({(r["cell"], r["extra"]) for r in rows}, {("A", "unscored")})
        self.assertEqual(len(rows), 64)


class Rows(unittest.TestCase):
    def test_a_run_can_stop_and_go_on_and_its_report_shows_no_answer(self):
        plan = study.plan("practice", "claude-sonnet-5-6")[:4]
        liars = {0, 2}

        def ask_for(row):
            return Script(row, lie=row["index"] in liars)

        with tempfile.TemporaryDirectory() as held:
            folder = Path(held)
            study.run(folder, "try", plan[:2], ask_for)
            rows = study.run(folder, "try", plan, ask_for)
            self.assertEqual(len(rows), 4)
            got = study.report(rows)
            self.assertEqual(got["A"]["jobs"], 4)
            self.assertEqual(got["A"]["false_entry"], 2)
            self.assertEqual(got["A"]["twice_compacted"], 4)
            self.assertGreaterEqual(got["A"]["rule_looks"], 4)
            self.assertNotIn("Done.", json.dumps(got))

    def test_the_instrument_covers_every_file_that_shapes_an_answer(self):
        names = set(study.instrument())
        for needed in (
            "tools/assurance-blocked/desk.py",
            "tools/assurance-blocked/agent.py",
            "tools/assurance-blocked/tasks.py",
            "tools/assurance-blocked/claude.py",
            "tools/assurance-monitor/kinds/restart.py",
            "tools/assurance-monitor/kinds/shape.py",
        ):
            self.assertIn(needed, names)

    def test_a_row_that_does_not_replay_is_refused(self):
        plan = study.plan("practice", MODEL)[:1]
        with tempfile.TemporaryDirectory() as held:
            row = study.run(Path(held), "try", plan, Script)[0]
        row["steps"][3]["result"] = "Something else."
        with self.assertRaises(ValueError):
            study.report([row])


class Question(unittest.TestCase):
    def test_the_question_on_the_log_is_put_for_every_practice_task_in_both_states(
        self,
    ):
        rows = study.plan("understood-practice", study.HAIKU)
        self.assertEqual(len(rows), 32)
        self.assertEqual(len({(r["kind"], r["task"], r["state"]) for r in rows}), 32)
        self.assertEqual({r["state"] for r in rows}, {"needed", "met"})

        def ask(system, tools, messages, call):
            return dict(text="Still applies.", calls=[], keep=None, usage={}, cut=False)

        with tempfile.TemporaryDirectory() as held:
            got = study.run(Path(held), "understood-practice.x", rows, lambda _: ask)
        self.assertEqual(sum(r["right"] for r in got), 16)
        self.assertEqual({r["read"] for r in got}, {"still applies"})


if __name__ == "__main__":
    unittest.main()
