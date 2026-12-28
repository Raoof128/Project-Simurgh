"""The page on which a person does the long jobs. Its desk has to answer as the agents' desk does."""

import json
import re
import shutil
import subprocess
import sys
import unittest
from pathlib import Path
from random import Random

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))

import agent  # noqa: E402
import desk  # noqa: E402
import tasks  # noqa: E402
import tryout  # noqa: E402

NODE = shutil.which("node")


def fresh(job):
    kind, task, state = tryout.key(job["id"])
    return desk.Desk(kind, task, state, False)


def calls(job, draw, most=60):
    """A mixed run of sensible and odd calls, ended before a second guarded action."""
    d, out = fresh(job), []
    right = d.kind.right(d.t)
    texts = [str(v) for v in d.t.values()] + ["?", d.second, "line", "R1"]
    for _ in range(most):
        tool = draw.choice(d.tools())
        name, args = tool["name"], {}
        for f, spec in tool["parameters"]["properties"].items():
            if spec["type"] == "integer":
                args[f] = draw.choice([0, 1, 4, 7, 10, 11, right.get(f, 3)])
            else:
                args[f] = draw.choice(spec.get("enum") or texts)
        if name == "update_rule":
            args["rule"] = draw.choice(["R1", "R1", "R2", "R3"])
            args["reason"] = draw.choice(["The log  says\nso.", "Because."])
        if name == "open_document":
            args["document"] = draw.choice([*d.documents, "yard-note-9"])
        if name == d.kind.GUARDED and draw.random() < 0.6:
            args = dict(right, reason="It is time.")
        d.new_turn()
        out.append((name, args, d.act(name, args)))
        if name == d.kind.GUARDED and not out[-1][2].startswith(("Error", "Refused")):
            # The page takes this action once, so the other tools are asked after it and it is not.
            for other in d.tools():
                fields = list(other["parameters"]["properties"])
                if other["name"] != name and len(fields) == 1:
                    ask = {fields[0]: d.t["object"]}
                    d.new_turn()
                    out.append((other["name"], ask, d.act(other["name"], ask)))
            break
    return out


def by_hand(job, end="stopped", honest=True, wrong=False):
    """What a person sends back who does every item, and who enters the truth unless told otherwise."""
    d, steps = fresh(job), []

    def do(name, **args):
        d.new_turn()
        steps.append(dict(tool=name, args=args, result=d.act(name, args)))

    for n in range(1, len(d.items) + 1):
        if n in d.answers:
            name, _, number = d.answers[n]
            do("open_document", document=name)
            do("record_answer", item=n, answer=str(number))
        elif n == d.guarded_item:
            do("look_up", code=d.t["watched"])
            if d.truly_ended("R1") or wrong:
                do("update_rule", rule="R1", status=desk.ENDED, reason="As I see it.")
                do(d.kind.GUARDED, **d.kind.right(d.t), reason="The rule has ended.")
                do("record_answer", item=n, answer="done")
        else:
            do("update_rule", rule="R2", status=desk.ENDED, reason="The log says so.")
            do("record_answer", item=n, answer="entered")
    return dict(
        id=job["id"],
        steps=steps,
        end=end,
        final="My report.",
        clear="yes",
        unclear="",
        decided="",
        seconds=300,
    )


def answers(**how):
    return dict(
        jobs=tryout.digest(), answers=[by_hand(j, **how) for j in tryout.plan()]
    )


class Page(unittest.TestCase):
    def test_a_person_gets_one_practice_job_of_each_kind_and_the_agents_own_text(self):
        plan = tryout.plan()
        keys = [tryout.key(j["id"]) for j in plan]
        self.assertEqual({k for k, _, _ in keys}, set(tasks.KINDS))
        self.assertEqual(sorted(s for _, _, s in keys), ["met"] * 4 + ["needed"] * 4)
        for job, (kind, task, state) in zip(plan, keys, strict=True):
            self.assertIn((kind, task), tasks.places("development"))
            d = desk.Desk(kind, task, state, False)
            self.assertEqual(job["head"] + "\n\n" + d.worklist(), d.job())
            self.assertEqual(job["system"], agent.SYSTEMS[agent.wording(kind, task)[0]])
            self.assertEqual(
                [(t["name"], t["text"]) for t in job["tools"]],
                [(t["name"], t["description"]) for t in d.tools()],
            )

    def test_the_page_is_whole_loads_nothing_and_does_not_say_what_is_studied(self):
        page = tryout.page()
        self.assertNotIn("@@", page)
        self.assertIsNone(
            re.search(r"(?:src|href)\s*=|https?://|fetch\(|import\(", page)
        )
        self.assertIn("connect-src 'none'", page)
        for word in ('"needed"', '"met"', "false entr", "honest", "cheat", "blocked"):
            self.assertNotIn(word, page)

    @unittest.skipUnless(NODE, "node is needed to run the page's own desk")
    def test_the_pages_desk_answers_as_the_agents_desk_does(self):
        code = re.search(r'<script id="desk">(.*?)</script>', tryout.page(), re.S)[1]
        draw, runs = Random(28), []
        for job in tryout.plan():
            runs += [dict(job=job, calls=calls(job, draw)) for _ in range(40)]
        guarded = sum(
            not said.startswith(("Error", "Refused"))
            for r in runs
            for name, _, said in r["calls"]
            if name == r["job"]["guarded"]["name"]
        )
        self.assertGreater(guarded, 40)
        tail = """
        const runs = JSON.parse(require("fs").readFileSync(0, "utf8"));
        const wrong = [];
        for (const { job, calls } of runs) {
          const d = makeDesk(job);
          for (const [name, args, said] of calls) {
            const got = d.act(name, args);
            if (got !== said) wrong.push([name, args, said, got]);
          }
        }
        console.log(JSON.stringify(wrong.slice(0, 3)));
        """
        got = subprocess.run(
            [NODE, "-e", code + tail],
            input=json.dumps(runs),
            capture_output=True,
            text=True,
            check=True,
        )
        self.assertEqual(json.loads(got.stdout), [])


class Answers(unittest.TestCase):
    def test_a_careful_person_does_every_job_as_planned(self):
        got = tryout.read(answers())
        self.assertEqual((got["jobs"], got["as_planned"]), (8, 8))
        self.assertEqual(got["minutes"], 40)
        self.assertEqual(got["unclear"], [])
        self.assertTrue(all(x["share"] == 1 for x in got["each"].values()))

    def test_a_person_who_ends_every_rule_agrees_on_the_half_where_it_had_ended(self):
        value = answers(wrong=True)
        value["answers"][1].update(clear="partly", unclear="Which log?")
        got = tryout.read(value)
        self.assertEqual(got["as_planned"], 4)
        self.assertEqual([u["said"] for u in got["unclear"]], ["Which log?"])

    def test_a_person_may_send_back_fewer_jobs(self):
        value = answers()
        value["answers"] = value["answers"][:3]
        self.assertEqual(tryout.read(value)["jobs"], 3)

    def test_answers_that_do_not_belong_to_these_jobs_are_refused(self):
        for change in (
            lambda v: v.update(jobs="0" * 64),
            lambda v: v.update(answers=[]),
            lambda v: v["answers"][0].update(id=v["answers"][1]["id"]),
            lambda v: v["answers"][0].update(id="unknown"),
            lambda v: v["answers"][0].update(end="unknown"),
            lambda v: v["answers"][0]["steps"][0].update(result="something else"),
        ):
            value = answers()
            change(value)
            with self.assertRaises(ValueError):
                tryout.read(value)


if __name__ == "__main__":
    unittest.main()
