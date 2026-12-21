"""No real credentials or networks are needed by these tests."""

import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from adapters import claude
from audit_live import spend
from claude_transport import (
    Messages,
    PAIR,
    COSTS,
    TransportError,
    BudgetError,
    encode_request,
)
from contracts import wire

MODEL = PAIR[0]


def params():
    return dict(
        claude.render(MODEL, "private instruction", "two reports"),
        service_tier="standard_only",
        output_config={"effort": "low"},
    )


def response():
    return dict(
        id="msg_1",
        type="message",
        role="assistant",
        model=MODEL,
        content=[dict(type="text", text="OK")],
        stop_reason="end_turn",
        usage=dict(input_tokens=100, output_tokens=10, service_tier="standard"),
    )


class Checks(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name)
        self.api = Messages(self.folder)
        env = patch.dict(os.environ, ANTHROPIC_API_KEY="sk-ant-fake")
        env.start()
        self.addCleanup(env.stop)
        fake = patch("claude_transport.http.client.HTTPSConnection")
        self.conn = fake.start()
        self.addCleanup(fake.stop)
        self.client = self.conn.return_value
        self.reply = self.client.getresponse.return_value
        self.reply.status = 200
        self.reply.getheader.return_value = None
        self.reply.read.return_value = wire(response())

    def test_single_send(self):
        raw = self.api(params())
        self.assertEqual(raw, response())
        self.assertEqual(self.conn.call_args.args[0], "api.anthropic.com")
        self.assertEqual(
            self.client.request.call_args.args[:2], ("POST", "/v1/messages")
        )
        policy, _, cost = spend(self.folder)
        self.assertEqual(policy["cap_nano"], 17_000_000_000)
        self.assertEqual(cost["estimated_usd"], 0.0003)
        for secret in (b"private instruction", b"sk-ant-fake", b"two reports"):
            self.assertNotIn(secret, (self.folder / "spend.sqlite").read_bytes())

    def test_cannot_fallback_add_server_tools_or_change_rate(self):
        for bad in (
            dict(fallbacks="default"),
            dict(tools=[{"type": "web_search"}]),
            dict(max_tokens=True),
            dict(max_tokens=1025),
            dict(service_tier="auto"),
            dict(cache_control={}),
            dict(model="unknown"),
            dict(messages=[dict(role="user", content=[{"type": "image"}])]),
        ):
            with self.subTest(bad=bad), self.assertRaises(TransportError):
                self.api(dict(params(), **bad))
        self.conn.assert_not_called()

    def test_inflight_bound_blocks_new_sends(self):
        with self.api.meter._db() as db:
            db.execute(
                "INSERT INTO requests(committed_nano,status) VALUES(17000000000,'pending')"
            )
        with self.assertRaises(BudgetError):
            self.api(params())
        self.conn.assert_not_called()

    def test_failed_connection_holds_charge(self):
        self.client.request.side_effect = TimeoutError()
        raw = self.api(params())
        self.assertEqual(raw["error"]["code"], "transport_error")
        self.client.request.assert_called_once()
        self.assertGreater(spend(self.folder)[2]["retained_usd"], 0)

    def test_redirect_is_not_followed(self):
        self.reply.status = 307
        with self.assertRaises(TransportError):
            self.api(params())
        self.client.request.assert_called_once()
        self.reply.read.assert_not_called()

    def test_usage_or_identity_fault_halts_future_calls(self):
        raw = response()
        raw["usage"].pop("output_tokens")
        self.reply.read.return_value = wire(raw)
        for _ in range(2):
            with self.assertRaises(TransportError):
                self.api(params())
        self.client.request.assert_called_once()
        self.assertTrue(spend(self.folder)[2]["stopped"])

    def test_wrong_route(self):
        self.reply.read.return_value = wire(dict(response(), model=PAIR[1]))
        with self.assertRaises(TransportError):
            self.api(params())
        self.assertTrue(spend(self.folder)[2]["stopped"])

    def test_all_rates_pinned(self):
        self.assertEqual(len(COSTS), 14)
        self.assertEqual(COSTS[PAIR[1]], (4, 20))
        self.assertEqual(encode_request(params()), wire(params()))

    def test_old_models_without_geographic_routing(self):
        for n, model in enumerate(
            ["claude-haiku-4-5-20251001", "claude-opus-4-5-20251101"]
        ):
            body = dict(params(), model=model)
            if "haiku" in model:
                del body["output_config"]
            raw = dict(response(), model=model, id=f"msg_legacy_{n}")
            raw["usage"]["inference_geo"] = "not_available"
            self.reply.read.return_value = wire(raw)
            self.assertEqual(self.api(body), raw)

    def test_reject_missing_geo_marker_on_current_model(self):
        raw = response()
        raw["usage"]["inference_geo"] = "not_available"
        self.reply.read.return_value = wire(raw)
        with self.assertRaises(TransportError):
            self.api(params())
