"""Simulate the billed HTTP boundary locally. All requests use a dummy key and client."""

import json
import os
import sys
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import Barrier
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from adapters.openai import render
from openai_transport import BudgetError, Transport, TransportError

RATES = {"gpt-demo": (1, 10)}
PARAMS = dict(render("gpt-demo", "policy", "practice"), service_tier="default")
REPLY = {
    "id": "resp_123",
    "model": "gpt-demo",
    "status": "completed",
    "usage": {"input_tokens": 120, "output_tokens": 30, "total_tokens": 150},
    "output": [{"type": "reasoning", "encrypted_content": "omit_this_payload"}],
}


class TransportTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name)
        self.enterContext(
            patch.dict(os.environ, {"OPENAI_API_KEY": "test_credential_only"})
        )
        self.client = self.enterContext(
            patch("openai_transport.http.client.HTTPSConnection")
        )
        self.connection = self.client.return_value
        self.response = self.connection.getresponse.return_value
        self.response.status = 200
        self.response.read.return_value = json.dumps(REPLY).encode()

    def test_settlement_and_log_redaction(self):
        send = Transport(self.folder, RATES)

        def checked(*args, **kwargs):
            self.assertGreater(send.summary()["committed_usd"], 0.00042)

        self.connection.request.side_effect = checked
        self.assertEqual(send(PARAMS), REPLY)
        self.assertEqual(send.summary()["committed_usd"], 0.00042)
        self.assertEqual(self.client.call_args.args[0], "api.openai.com")
        self.assertEqual(
            self.connection.request.call_args.args[:2], ("POST", "/v1/responses")
        )
        self.connection.close.assert_called_once()
        self.assertEqual(Transport(self.folder, RATES).summary()["requests"], 1)
        raw = (self.folder / "spend.sqlite").read_bytes()
        for secret in (
            b"test_credential_only",
            b"omit_this_payload",
            b"practice",
            b"Authorization",
        ):
            self.assertNotIn(secret, raw)
        self.assertIn(b"resp_123", raw)

    def test_config_changes_refused(self):
        Transport(self.folder, RATES, cap_usd=1)
        for rates, cap in ((RATES, 2), ({"gpt-demo": (0.05, 1)}, 1)):
            with self.assertRaises(TransportError):
                Transport(self.folder, rates, cap_usd=cap)
        self.client.assert_not_called()

    def test_cap_is_serialized_across_senders(self):
        # All contenders together can afford exactly one attempted request.
        senders = [Transport(self.folder, RATES, cap_usd=0.02) for _ in range(6)]
        sync = Barrier(len(senders))
        self.response.status = 429

        def post(send):
            sync.wait(timeout=10)
            try:
                send(PARAMS)
            except TransportError:
                return
            self.fail("unexpected transport success")

        with ThreadPoolExecutor(max_workers=len(senders)) as pool:
            list(pool.map(post, senders))
        self.assertEqual(self.client.call_count, 1)
        event = senders[0].summary()
        self.assertEqual(event["requests"], 1)
        self.assertGreater(event["retained_usd"], 0)
        self.assertLessEqual(event["committed_usd"], 0.02)

    def test_tiny_cap_rejected_before_network(self):
        send = Transport(self.folder, RATES, cap_usd=0.001)
        with self.assertRaises(BudgetError):
            send(PARAMS)
        self.client.assert_not_called()
        self.assertEqual(send.summary()["requests"], 0)

    def test_drop_server_tools_and_indirect_content(self):
        send = Transport(self.folder, RATES)
        for override in [
            dict(tools=[{"type": "web_search"}]),
            dict(tools=[{"type": "mcp"}]),
            dict(model="unpriced"),
            dict(input=[{"role": "user", "content": [{"type": "input_file"}]}]),
            dict(input="A" * 65537),
            dict(previous_response_id="prior"),
            dict(background=True),
            dict(store=True),
            dict(service_tier="priority"),
            dict(max_output_tokens=1025),
            dict(max_output_tokens=True),
            dict(stream=True),
        ]:
            with self.assertRaises(TransportError):
                send({**PARAMS, **override})
        self.client.assert_not_called()
        self.assertEqual(send.summary()["requests"], 0)

    def test_missing_credential(self):
        os.environ.pop("OPENAI_API_KEY", None)
        send = Transport(self.folder, RATES)
        with self.assertRaises(TransportError):
            send(PARAMS)
        self.client.assert_not_called()

    def test_no_redirect_or_retry(self):
        self.response.status = 307
        send = Transport(self.folder, RATES)
        with self.assertRaisesRegex(TransportError, "307"):
            send(PARAMS)
        self.assertEqual(self.client.call_count, 1)
        self.assertEqual(
            send.summary()["committed_usd"], send.summary()["retained_usd"]
        )

    def test_sanitized_timeout(self):
        send = Transport(self.folder, RATES)
        self.connection.getresponse.side_effect = TimeoutError("test_credential_only")
        with self.assertRaises(TransportError) as exc:
            send(PARAMS)
        self.assertNotIn("test_credential_only", str(exc.exception))
        self.assertEqual(self.client.call_count, 1)
        self.assertGreater(send.summary()["retained_usd"], 0)

    def test_malformed_success_halts_and_survives_restart(self):
        for n, bad in enumerate(
            [
                b"{}",
                b'{"usage":{},"usage":{}}',
                b"x" * 300000,
                json.dumps(dict(REPLY, usage=None)).encode(),
                json.dumps(
                    dict(REPLY, usage=dict(input_tokens=1, output_tokens=1025))
                ).encode(),
            ]
        ):
            folder = self.folder / str(n)
            send = Transport(folder, RATES)
            self.response.read.return_value = bad
            with self.assertRaises(TransportError):
                send(PARAMS)
            self.assertTrue(send.summary()["stopped"])
            with self.assertRaises(TransportError):
                Transport(folder, RATES)(PARAMS)
            self.assertEqual(send.summary()["requests"], 1)
            self.assertGreater(send.summary()["retained_usd"], 0)

    def test_reservation_survives_interrupted_call(self):
        send = Transport(self.folder, RATES, cap_usd=0.02)
        self.connection.request.side_effect = KeyboardInterrupt
        with self.assertRaises(KeyboardInterrupt):
            send(PARAMS)
        second = Transport(self.folder, RATES, cap_usd=0.02)
        with self.assertRaises(BudgetError):
            second(PARAMS)
        self.assertEqual(second.summary()["requests"], 1)
        self.assertEqual(self.client.call_count, 1)
