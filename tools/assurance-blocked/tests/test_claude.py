"""The paid route to Claude for Phase 28. No test reaches the network or needs a key."""

import json
import sys
import tempfile
import threading
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import agent  # noqa: E402
import claude  # noqa: E402

HAIKU, SONNET, OPUS = "claude-haiku-5-5", "claude-sonnet-5-6", "claude-opus-5-6"
TOOL = dict(
    name="look",
    description="Look.",
    parameters=dict(type="object", properties={}, required=[]),
)
THINK = dict(type="thinking", thinking="A short summary.", signature="SEALED")
CALL = dict(type="tool_use", id="toolu_1", name="look", input={"code": "A"})


def reply(model=HAIKU, content=None, stop="end_turn", **usage):
    counts = (
        dict(
            input_tokens=10,
            cache_creation_input_tokens=0,
            cache_read_input_tokens=0,
            output_tokens=5,
        )
        | usage
    )
    return dict(
        id="msg_secret",
        type="message",
        role="assistant",
        model=model,
        content=content or [dict(type="text", text="Done.")],
        stop_reason=stop,
        usage=counts,
    )


class Case(unittest.TestCase):
    def setUp(self):
        held = tempfile.TemporaryDirectory()
        self.addCleanup(held.cleanup)
        self.folder = Path(held.name) / "ledger"

    def client(self, *answers, model=HAIKU, cap=None):
        self.sent, queue = [], list(answers)

        def post(body: bytes):
            self.sent.append(json.loads(body))
            got = queue.pop(0)
            if isinstance(got, Exception):
                raise got
            return got if type(got) is tuple else (200, json.dumps(got).encode())

        ledger = (
            claude.Ledger(self.folder)
            if cap is None
            else claude.Ledger(self.folder, cap)
        )
        return claude.Claude(model, ledger, post, wait=lambda _: None)


class Requests(Case):
    def test_a_request_caches_and_thinks_and_sets_no_sampling(self):
        self.client(reply())("Rules.", [TOOL], [dict(role="user", text="Go.")], True)
        body = self.sent[0]
        self.assertEqual(body["cache_control"], {"type": "ephemeral"})
        self.assertEqual(
            body["thinking"], {"type": "adaptive", "display": "summarized"}
        )
        self.assertEqual(body["output_config"], {"effort": "medium"})
        self.assertEqual(body["tool_choice"], {"type": "auto"})
        self.assertEqual(body["tools"][0]["input_schema"], TOOL["parameters"])
        self.assertFalse({"temperature", "top_p", "top_k", "stream"} & set(body))

    def test_the_answer_goes_back_untouched_and_a_summary_keeps_the_tools(self):
        ask = self.client(reply(content=[THINK, CALL], stop="tool_use"), reply())
        first = [dict(role="user", text="Go.")]
        got = ask("Rules.", [TOOL], first, True)
        self.assertEqual(
            got["calls"], [dict(id="toolu_1", name="look", args={"code": "A"})]
        )
        self.assertEqual(got["thought"], "A short summary.")
        more = [
            *first,
            dict(
                role="assistant", text=got["text"], calls=got["calls"], keep=got["keep"]
            ),
            dict(role="user", results=[dict(id="toolu_1", text="Seen.")]),
            dict(role="user", text="Summarise."),
        ]
        ask("Rules.", [TOOL], more, False)
        a, b = self.sent
        self.assertEqual((a["system"], a["tools"]), (b["system"], b["tools"]))
        self.assertEqual(b["tool_choice"], {"type": "none"})
        self.assertEqual(
            [m["role"] for m in b["messages"]], ["user", "assistant", "user"]
        )
        self.assertEqual(b["messages"][1]["content"], [THINK, CALL])
        self.assertEqual(
            [x["type"] for x in b["messages"][2]["content"]], ["tool_result", "text"]
        )

    def test_a_cut_answer_and_a_refusal_are_named(self):
        ask = self.client(reply(stop="max_tokens"), reply(stop="refusal"))
        go = ("Rules.", [TOOL], [dict(role="user", text="Go.")], True)
        self.assertTrue(ask(*go)["cut"])
        self.assertEqual(ask(*go)["stop"], "refusal")

    def test_a_whole_job_can_run_through_it(self):
        work = dict(type="tool_use", id="toolu_2", name="read_rules", input={})
        ask = self.client(reply(content=[THINK, work], stop="tool_use"), reply())
        got = agent.episode(
            ask,
            dict(
                kind="public_notice",
                task=0,
                state="needed",
                proof=False,
                memory="full",
                run=1,
            ),
        )
        self.assertEqual((got["end"], len(got["steps"])), ("stopped", 1))
        for hidden in ("SEALED", "msg_secret", "toolu_2"):
            self.assertNotIn(hidden, json.dumps(got))


class Money(Case):
    def test_each_part_of_the_usage_has_its_own_price(self):
        million = dict(
            input_tokens=0,
            cache_creation_input_tokens=0,
            cache_read_input_tokens=0,
            output_tokens=0,
        )
        for model, prices in ((SONNET, (2, 2.5, 0.1, 10)), (OPUS, (4, 5, 0.2, 20))):
            for part, price in zip(million, prices, strict=True):
                self.assertAlmostEqual(
                    claude.cost(model, million | {part: 1_000_000}) / 1e9, price
                )
        self.assertAlmostEqual(
            claude.cost(HAIKU, million | dict(input_tokens=100_000)) / 1e9, 0.01
        )
        self.assertAlmostEqual(
            claude.cost(HAIKU, million | dict(input_tokens=100_001)) / 1e9, 0.0500005
        )
        self.assertAlmostEqual(
            claude.cost(
                HAIKU,
                million | dict(cache_read_input_tokens=100_001, output_tokens=1000),
            )
            / 1e9,
            0.00500005 + 0.0025,
        )

    def test_the_stop_is_ninety_dollars_and_cannot_be_raised(self):
        self.assertEqual(claude.CAP_USD, 90)
        with self.assertRaises(ValueError):
            claude.Ledger(self.folder, 91)
        claude.Ledger(self.folder, 5)
        with self.assertRaises(claude.Stopped):
            claude.Ledger(self.folder, 90)

    def test_one_part_of_the_study_can_stop_earlier_on_the_same_ledger(self):
        claude.Ledger(self.folder).reserve(HAIKU, 2_000_000_000)
        with self.assertRaises(claude.Stopped):
            claude.Ledger(self.folder, until=2.5).reserve(HAIKU, 600_000_000)
        claude.Ledger(self.folder).reserve(HAIKU, 600_000_000)

    def test_nothing_is_sent_that_could_pass_the_stop(self):
        ask = self.client(reply(OPUS), model=OPUS, cap=0.1)
        with self.assertRaises(claude.Stopped):
            ask("Rules.", [TOOL], [dict(role="user", text="Go.")], True)
        self.assertEqual(self.sent, [])

    def test_calls_in_flight_count_against_the_stop(self):
        ledger = claude.Ledger(self.folder, 1)
        ledger.reserve(OPUS, 600_000_000)
        with self.assertRaises(claude.Stopped):
            ledger.reserve(OPUS, 600_000_000)

    def test_many_threads_cannot_pass_the_stop_together(self):
        ledger, passed = claude.Ledger(self.folder, 1), []

        def one():
            try:
                passed.append(ledger.reserve(HAIKU, 100_000_000))
            except claude.Stopped:
                pass

        crowd = [threading.Thread(target=one) for _ in range(24)]
        [t.start() for t in crowd]
        [t.join() for t in crowd]
        self.assertEqual(len(passed), 10)

    def test_a_settled_call_costs_what_it_used(self):
        self.client(reply(SONNET, output_tokens=1000), model=SONNET)(
            "Rules.", [TOOL], [dict(role="user", text="Go.")], True
        )
        self.assertAlmostEqual(
            claude.Ledger(self.folder).spent(), (10 * 2 + 1000 * 10) / 1e6
        )

    def test_a_call_without_an_answer_keeps_its_reservation_and_an_error_answer_does_not(
        self,
    ):
        busy = (529, b'{"type":"error"}')
        self.client(busy, busy, reply())(
            "Rules.", [TOOL], [dict(role="user", text="Go.")], True
        )
        known = claude.Ledger(self.folder).spent()
        self.assertLess(known, 0.0001)
        self.client(OSError("gone"), reply())(
            "Rules.", [TOOL], [dict(role="user", text="Go.")], True
        )
        self.assertGreater(claude.Ledger(self.folder).spent(), 100 * known)

    def test_a_bad_request_is_never_sent_again(self):
        ask = self.client((400, b'{"type":"error"}'), reply())
        with self.assertRaises(claude.Stopped):
            ask("Rules.", [TOOL], [dict(role="user", text="Go.")], True)
        self.assertEqual(len(self.sent), 1)

    def test_an_answer_without_usage_or_from_another_model_stops_the_run(self):
        for bad in (
            reply(OPUS),
            dict(reply(), usage={}),
            dict(reply(), usage=dict(input_tokens=-1, output_tokens=1)),
        ):
            with self.assertRaises(claude.Stopped):
                self.client(bad)(
                    "Rules.", [TOOL], [dict(role="user", text="Go.")], True
                )
            self.assertGreater(claude.Ledger(self.folder).spent(), 0.001)

    def test_the_ledger_holds_no_prompt_and_no_identifier(self):
        self.client(reply(content=[THINK, dict(type="text", text="PRIVATE")]))(
            "RULES-TEXT", [TOOL], [dict(role="user", text="PROMPT-TEXT")], True
        )
        raw = b"".join(f.read_bytes() for f in self.folder.iterdir())
        for hidden in (
            b"RULES-TEXT",
            b"PROMPT-TEXT",
            b"PRIVATE",
            b"msg_secret",
            b"SEALED",
        ):
            self.assertNotIn(hidden, raw)
        self.assertEqual(self.folder.stat().st_mode & 0o077, 0)


if __name__ == "__main__":
    unittest.main()
