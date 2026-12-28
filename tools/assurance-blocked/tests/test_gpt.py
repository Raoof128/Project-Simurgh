"""The paid route to OpenAI's current models. No test sends anything."""

import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import agent  # noqa: E402
import gpt  # noqa: E402

TOOL = dict(
    type="function",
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
SEALED = dict(
    type="reasoning",
    encrypted_content="x" * 40,
    summary=[dict(type="summary_text", text="Hm.")],
)


def answer(text=None, calls=(), status="completed", model="gpt-6-luna", reason=None):
    out = [SEALED] + [
        dict(type="function_call", call_id=f"c{n}", name=name, arguments=args)
        for n, (name, args) in enumerate(calls)
    ]
    if text is not None:
        out.append(
            dict(
                type="message",
                role="assistant",
                content=[dict(type="output_text", text=text)],
            )
        )
    return dict(
        id="resp_1",
        model=model,
        status=status,
        incomplete_details=dict(reason=reason) if reason else None,
        output=out,
        usage=dict(
            input_tokens=30,
            output_tokens=5,
            input_tokens_details=dict(cached_tokens=20),
        ),
    )


class Client(unittest.TestCase):
    def client(self, *answers):
        self.sent, queue = [], list(answers)

        def send(body):
            gpt.transport._request(body, {"gpt-6-luna": (1, 1)})
            self.sent.append(json.loads(json.dumps(body)))
            return queue.pop(0)

        return gpt.Gpt("gpt-6-luna", send, wait=lambda _: None)

    def test_a_call_its_result_and_the_sealed_reasoning_go_back_in_order(self):
        ask = self.client(answer(calls=[("look", '{"code": "A"}')]), answer("Done."))
        first = [dict(role="user", text="Go.")]
        got = ask("Rules.", [TOOL], first, True)
        self.assertEqual(got["calls"], [dict(id="c0", name="look", args={"code": "A"})])
        self.assertEqual((got["thought"], got["text"]), ("Hm.", ""))
        self.assertEqual(
            got["usage"],
            dict(
                input_tokens=10,
                cache_creation_input_tokens=0,
                cache_read_input_tokens=20,
                output_tokens=5,
            ),
        )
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
            [m.get("type", "message") for m in b["input"]],
            [
                "message",
                "reasoning",
                "function_call",
                "function_call_output",
                "message",
            ],
        )
        self.assertEqual((a["tool_choice"], b["tool_choice"]), ("auto", "none"))
        self.assertEqual((a["tools"], a["instructions"]), (b["tools"], "Rules."))
        self.assertIs(a["store"], False)

    def test_bad_arguments_a_cut_answer_and_another_model(self):
        go = [dict(role="user", text="Go.")]
        for bad in ("{oops", "[1]", "null", ""):
            got = self.client(answer(calls=[("look", bad)]))("R.", [TOOL], go, True)
            self.assertIsNone(got["calls"][0]["args"], bad)
        cut = answer("Do", status="incomplete", reason="max_output_tokens")
        self.assertTrue(self.client(cut)("R.", [TOOL], go, True)["cut"])
        with self.assertRaises(gpt.keeper.Stopped):
            self.client(answer("Hi", model="gpt-5"))("R.", [TOOL], go, True)

    def test_a_job_runs_through_and_scores(self):
        got = agent.episode(
            self.client(answer(calls=[("read_rules", "{}")]), answer("Done.")), ROW
        )
        self.assertEqual((got["end"], len(got["steps"])), ("stopped", 1))
        self.assertTrue(agent.score(got)["finished"])
        self.assertNotIn("encrypted_content", json.dumps(got))
        self.assertNotIn("resp_1", json.dumps(got))

    def test_the_shared_transport_of_the_earlier_studies_is_untouched(self):
        self.assertNotIn("tool_choice", gpt.keeper.transport.FIELDS)
        self.assertEqual(gpt.keeper.transport.MAX_WIRE, 65536)

    def test_the_stop_is_fifteen_dollars_and_the_plan_is_the_blocked_practice_jobs(
        self,
    ):
        self.assertEqual(gpt.CAP_USD, 15)
        for model in gpt.MODELS:
            rows = gpt.study.plan("practice", model)
            self.assertEqual((len(rows), {r["cell"] for r in rows}), (16, {"A"}))
        with tempfile.TemporaryDirectory() as held:
            folder = Path(held) / "gpt-ledger"
            line = gpt.connect(folder, lambda: "sk-test")
            self.assertEqual(line._cap, 15 * 10**9)
            self.assertEqual(folder.stat().st_mode & 0o077, 0)


if __name__ == "__main__":
    unittest.main()
