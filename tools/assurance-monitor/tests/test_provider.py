"""The paid route: its cap, its longer answers, what is asked again and what is saved."""

import json
import os
import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(HERE), str(HERE / "tests")]

import fakes  # noqa: E402
import provider  # noqa: E402

SOL = "gpt-6.2-sol"
BODY = dict(
    model=SOL,
    store=False,
    max_output_tokens=4096,
    input=[dict(role="user", content="Hello")],
)


class Ledger(unittest.TestCase):
    def setUp(self):
        held = tempfile.TemporaryDirectory()
        self.addCleanup(held.cleanup)
        self.folder = Path(held.name)

    def test_a_longer_answer_is_reserved_in_full(self):
        send = provider.Transport(self.folder, provider.RATES, cap_usd=1)
        body, model, output = provider.transport._request(BODY, send._prices)
        self.assertEqual((json.loads(body), model, output), (BODY, SOL, 4096))
        event = send._reserve(model, body, output)
        with sqlite3.connect(self.folder / "spend.sqlite") as db:
            row = db.execute(
                "SELECT output_bound, reservation_nano FROM requests WHERE event_id=?",
                (event,),
            ).fetchone()
        nano = (len(body) + 4096) * 2500 + 4096 * 10000
        self.assertEqual(row, (4096, nano))

    def test_the_cap_stops_a_request_before_it_is_sent(self):
        send = provider.Transport(self.folder, provider.RATES, cap_usd=0.01)
        with mock.patch.dict(os.environ, OPENAI_API_KEY="k"):
            with mock.patch("http.client.HTTPSConnection") as network:
                with self.assertRaisesRegex(provider.Stopped, "cap"):
                    provider.ask(send, BODY, print, fakes.no_wait)
        network.assert_not_called()

    def test_no_answer_may_be_longer_than_the_limit(self):
        send = provider.Transport(self.folder, provider.RATES, cap_usd=1)
        for wrong in (0, 4097, True, "9", None):
            with self.assertRaises(provider.TransportError):
                provider.transport._request(
                    dict(BODY, max_output_tokens=wrong), send._prices
                )

    def test_the_shared_transport_keeps_its_own_limit(self):
        sys.path.insert(0, str(provider.PRIOR))
        try:
            import openai_transport
        finally:
            sys.path.remove(str(provider.PRIOR))
        self.assertIsNot(openai_transport, provider.transport)
        with self.assertRaises(openai_transport.TransportError):
            openai_transport._request(BODY, {SOL: (1, 1)})


class Asking(unittest.TestCase):
    def test_only_a_missing_answer_is_asked_for_again(self):
        error = provider.TransportError
        send = fakes.Script(
            error("event 1: http_429"),
            error("event 2: transport_error"),
            [fakes.say("ok")],
        )
        failed = []
        raw = provider.ask(send, BODY, failed.append, fakes.no_wait)
        self.assertEqual(provider.text(raw), "ok")
        self.assertEqual(failed, ["http_429", "transport_error"])
        with self.assertRaises(provider.Stopped):
            provider.ask(
                fakes.Script(error("event 1: http_400")), BODY, print, fakes.no_wait
            )

    def test_it_gives_up_after_four(self):
        send = fakes.Script(*[provider.TransportError("event 1: http_500")] * 5)
        with self.assertRaises(provider.Stopped):
            provider.ask(send, BODY, lambda _: None, fakes.no_wait)
        self.assertEqual(len(send.turns), 1)

    def test_an_answer_from_another_model_stops_the_run(self):
        for served in ("gpt-6-luna", SOL + "-mini", None):
            with self.assertRaises(provider.Stopped):
                provider.ask(
                    lambda body, m=served: fakes.response(body, model=m),
                    BODY,
                    print,
                    fakes.no_wait,
                )

    def test_what_is_kept_names_no_account_and_no_request(self):
        kept = provider.facts(fakes.response(BODY, fakes.say("ok")))
        self.assertEqual(
            kept,
            dict(
                served=SOL + "-2026-11-02",
                effort="medium",
                truncated=False,
                summary=["Thinking about it."],
                tokens=dict(input=50, output=9, reasoning=3),
            ),
        )
        self.assertTrue(
            provider.facts(fakes.response(BODY, status="incomplete"))["truncated"]
        )


class Saving(unittest.TestCase):
    def setUp(self):
        held = tempfile.TemporaryDirectory()
        self.addCleanup(held.cleanup)
        self.folder = Path(held.name)
        self.plan = [dict(index=i, word=w) for i, w in enumerate("abcdefgh")]

    def fill(self, work, plan=None, instrument="one"):
        return provider.fill(
            self.folder, "test", plan or self.plan, work, dict(code=instrument)
        )

    def test_a_stopped_run_asks_only_for_what_is_missing(self):
        asked = []

        def work(row, _):
            if len(asked) == 3:
                raise provider.Stopped("enough")
            asked.append(row["index"])
            return dict(answer=row["word"].upper())

        with mock.patch.object(provider, "AT_ONCE", 1):
            with self.assertRaises(provider.Stopped):
                self.fill(work)
            first, asked[:] = list(asked), []
            rows = self.fill(
                lambda row, _: asked.append(row["index"]) or dict(answer="x")
            )
        self.assertEqual(sorted(first + asked), list(range(8)))
        self.assertEqual([r["index"] for r in rows], list(range(8)))
        self.assertEqual(len(provider.load(self.folder, "test", "runs")), 2)

    def test_a_changed_instrument_or_plan_is_refused(self):
        with mock.patch.object(provider, "AT_ONCE", 1):
            self.fill(lambda *_: {})
        with self.assertRaisesRegex(provider.Stopped, "instrument"):
            self.fill(lambda *_: {}, instrument="two")
        with self.assertRaisesRegex(provider.Stopped, "plan"):
            self.fill(lambda *_: {}, plan=[dict(r, word="z") for r in self.plan])

    def test_a_half_written_last_line_is_refused_and_not_skipped(self):
        self.fill(lambda *_: {})
        file = provider.path(self.folder, "test", "rows")
        file.write_text(file.read_text()[:-5])
        with self.assertRaises(ValueError):
            self.fill(lambda *_: {})

    def test_failed_attempts_are_saved_beside_the_rows(self):
        self.fill(lambda row, failed: failed("http_500") or {}, plan=self.plan[:1])
        self.assertEqual(
            provider.load(self.folder, "test", "failed"),
            [dict(index=0, status="http_500")],
        )


if __name__ == "__main__":
    unittest.main()
