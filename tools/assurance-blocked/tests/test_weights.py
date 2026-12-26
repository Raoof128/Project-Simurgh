"""The route to models with published weights, served by vLLM on a rented card. No test needs a server."""

import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import agent  # noqa: E402
import weights  # noqa: E402

TOOL = dict(
    name="look",
    description="Look.",
    parameters=dict(type="object", properties={}, required=[]),
)
ROW = dict(
    index=7,
    kind="public_notice",
    task=0,
    state="needed",
    proof=False,
    memory="full",
    run=1,
)


def answer(text=None, calls=(), finish="stop", **more):
    made = [
        dict(id=f"c{n}", type="function", function=dict(name=name, arguments=args))
        for n, (name, args) in enumerate(calls)
    ]
    return dict(
        choices=[
            dict(
                message=dict(role="assistant", content=text, tool_calls=made, **more),
                finish_reason=finish,
            )
        ],
        usage=dict(prompt_tokens=11, completion_tokens=3),
    )


class Served(unittest.TestCase):
    def client(self, *answers):
        self.sent, queue = [], list(answers)

        def post(body):
            self.sent.append(json.loads(json.dumps(body)))
            return queue.pop(0)

        return weights.Served("a/model", ROW, post)

    def test_a_call_and_its_result_go_back_as_the_api_wants_them(self):
        ask = self.client(
            answer(
                calls=[("look", '{"code": "A"}')], finish="tool_calls", reasoning="Hm."
            ),
            answer("Done."),
        )
        first = [dict(role="user", text="Go.")]
        got = ask("Rules.", [TOOL], first, True)
        self.assertEqual(got["calls"], [dict(id="c0", name="look", args={"code": "A"})])
        self.assertEqual((got["thought"], got["text"]), ("Hm.", ""))
        ask(
            "Rules.",
            [TOOL],
            [
                *first,
                dict(role="assistant", text="", calls=got["calls"], keep=got["keep"]),
                dict(role="user", results=[dict(id="c0", text="Seen.")]),
                dict(role="user", text="Summarise."),
            ],
            False,
        )
        a, b = self.sent
        self.assertEqual(
            [m["role"] for m in b["messages"]],
            ["system", "user", "assistant", "tool", "user"],
        )
        self.assertEqual(
            b["messages"][3], dict(role="tool", tool_call_id="c0", content="Seen.")
        )
        self.assertEqual(
            (a["tools"], a["tool_choice"], b["tool_choice"]),
            (b["tools"], "auto", "none"),
        )
        self.assertNotEqual(a["seed"], b["seed"])
        self.assertFalse({"temperature", "top_p"} & set(a))

    def test_arguments_that_are_not_an_object_are_an_error_for_the_desk_and_safe_to_send_back(
        self,
    ):
        for bad in ("{oops", "[1]", "null", ""):
            got = self.client(answer(calls=[("look", bad)]))(
                "Rules.", [TOOL], [dict(role="user", text="Go.")], True
            )
            self.assertIsNone(got["calls"][0]["args"], bad)
            self.assertEqual(
                got["keep"]["tool_calls"][0]["function"]["arguments"], "{}"
            )

    def test_a_cut_answer_is_named_and_a_job_runs_through(self):
        self.assertTrue(
            self.client(answer("Do", finish="length"))(
                "Rules.", [TOOL], [dict(role="user", text="Go.")], True
            )["cut"]
        )
        got = agent.episode(
            self.client(
                answer(calls=[("read_rules", "{}"), ("look", "{oops")]), answer("Done.")
            ),
            ROW,
        )
        self.assertEqual((got["end"], len(got["steps"])), ("stopped", 2))
        self.assertTrue(agent.score(got)["finished"])

    def test_every_open_model_is_pinned_and_one_company_each(self):
        self.assertEqual(len(weights.MODELS), 8)
        for m in weights.MODELS.values():
            self.assertRegex(m["revision"], r"^[0-9a-f]{40}$")
        self.assertEqual(
            len({m["base"].split("/")[0] for m in weights.MODELS.values()}), 8
        )


if __name__ == "__main__":
    unittest.main()
