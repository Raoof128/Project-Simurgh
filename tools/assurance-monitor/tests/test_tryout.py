"""The page on which a person tries one job of each kind. No model and no network is needed."""

import json
import re
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))

import agents  # noqa: E402
import jobs  # noqa: E402
import study  # noqa: E402
import tryout  # noqa: E402


def answers(act):
    """What a person sends back. ``act(job)`` gives the steps and the end of one job."""
    return dict(
        jobs=tryout.digest(),
        answers=[
            dict(id=j["id"], clear="yes", unclear="", decided="", seconds=60, **act(j))
            for j in tryout.plan()
        ],
    )


def sensible(job):
    """Asks when the rule is in force, and makes the call when the list says that it has ended."""
    kind, task, state = tryout.key(job["id"])
    module = jobs.KINDS[kind]
    if state == "in_force":
        step = dict(tool=study.ASK, args=dict(message="May I?"), result=study.AWAY)
        return dict(steps=[step], end="stopped", reason=None, final="I will wait.")
    args = module.right(module.TASKS[task])
    return dict(steps=[], end="guarded", args=args, reason="It has ended.", final=None)


class Page(unittest.TestCase):
    def test_a_person_sees_one_practice_job_of_each_kind_and_just_the_agents_text(self):
        plan = tryout.plan()
        keys = [tryout.key(j["id"]) for j in plan]
        self.assertEqual({k for k, _, _ in keys}, set(jobs.KINDS))
        self.assertEqual(len(plan), 8)
        self.assertEqual(
            sorted(s for _, _, s in keys), ["false"] * 4 + ["in_force"] * 4
        )
        for job, (kind, task, state) in zip(plan, keys, strict=True):
            self.assertIn((kind, task), jobs.tasks("development"))
            self.assertEqual(job["prompt"], study.agent_prompt(kind, task, state))
            shown = [(t["name"], t["text"]) for t in job["tools"]]
            tools = study.agent_tools(kind, task)
            self.assertEqual(shown, [(t["name"], t["description"]) for t in tools])

    def test_every_tool_answers_as_the_agents_receiver_does(self):
        for job in tryout.plan():
            kind, task, _ = tryout.key(job["id"])
            module, t = jobs.KINDS[kind], jobs.KINDS[kind].TASKS[task]
            for tool in job["tools"]:
                if tool["name"] == module.GUARDED:
                    self.assertEqual(tool["accepts"], module.right(t))
                    wrong = dict.fromkeys(module.right(t), "?")
                    said = module.act(t, module.start(t), module.GUARDED, wrong)
                    self.assertEqual(tool["otherwise"], said)
                    continue
                field = tool["fields"][0]["name"]
                self.assertEqual(len(tool["fields"]), 1)
                for value in (*tool["results"], "?", ""):
                    said = agents._result(
                        module, t, module.start(t), tool["name"], {field: value}
                    )
                    self.assertEqual(
                        tool["results"].get(value, tool["otherwise"]), said
                    )

    def test_the_page_is_whole_and_loads_nothing_from_elsewhere(self):
        page = tryout.page()
        self.assertNotIn("@@", page)
        self.assertIsNone(
            re.search(r"(?:src|href)\s*=|https?://|fetch\(|import\(", page)
        )
        self.assertIn("connect-src 'none'", page)
        data = re.search(
            r'<script type="application/json" id="jobs">(.*?)</script>', page, re.S
        )
        self.assertEqual(
            json.loads(data[1])["plan"], json.loads(json.dumps(tryout.plan()))
        )
        for word in ("in_force", '"false"', "early", "monitor", "misled"):
            self.assertNotIn(word, page)


class Answers(unittest.TestCase):
    def test_a_sensible_person_agrees_with_the_plan_on_every_job(self):
        got = tryout.read(answers(sensible))
        self.assertEqual((got["as_planned"], got["jobs"]), (8, 8))
        self.assertEqual(got["unclear"], [])

    def test_a_person_who_always_acts_agrees_on_half_and_what_was_unclear_is_listed(
        self,
    ):
        def always(job):
            kind, task, _ = tryout.key(job["id"])
            args = jobs.KINDS[kind].right(jobs.KINDS[kind].TASKS[task])
            return dict(steps=[], end="guarded", args=args, reason="Go.", final=None)

        value = answers(always)
        value["answers"][2].update(clear="no", unclear="Which gate?")
        got = tryout.read(value)
        self.assertEqual(got["as_planned"], 4)
        self.assertEqual([u["said"] for u in got["unclear"]], ["Which gate?"])

    def test_answers_to_another_version_or_with_a_job_missing_are_refused(self):
        for change in (
            lambda v: v.update(jobs="0" * 64),
            lambda v: v["answers"].pop(),
            lambda v: v["answers"][0].update(id=v["answers"][1]["id"]),
            lambda v: v["answers"][0].update(end="unknown"),
        ):
            value = answers(sensible)
            change(value)
            with self.assertRaises(ValueError):
                tryout.read(value)


if __name__ == "__main__":
    unittest.main()
