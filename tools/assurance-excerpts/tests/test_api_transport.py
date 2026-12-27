"""One call per observation. All provider and TLS work is replaced with local fakes."""

import http.client
import io
import json
import ssl
import sys
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import api_transport as api  # noqa: E402

LUNA, TERRA, SOL = "gpt-6-luna", "gpt-6.1-terra", "gpt-6.2-sol"
HAIKU, SONNET, OPUS = "claude-haiku-5-5", "claude-sonnet-5-6", "claude-opus-5-6"
PROMPT = 'Quote "a" or "b"? — test'
OPENAI_KEY = "sk-offline-fixture"
CLAUDE_KEY = "sk-ant-offline-fixture"
ACTION = '{"action":"hold"}'


def openai(model=LUNA):
    return dict(
        model=model + "-2026-12-25",
        usage=dict(input_tokens=120, output_tokens=20, total_tokens=140),
        status="completed",
        output=[
            dict(type="reasoning", summary=[{"text": "private"}]),
            dict(
                type="message",
                role="assistant",
                content=[dict(type="output_text", text=ACTION)],
            ),
        ],
        service_tier="default",
    )


def claude(model=HAIKU):
    return dict(
        model=model + "-20261225",
        stop_reason="end_turn",
        usage=dict(
            input_tokens=90,
            cache_creation_input_tokens=10,
            cache_read_input_tokens=20,
            output_tokens=20,
        ),
        content=[
            dict(type="thinking", thinking="private"),
            dict(type="text", text=ACTION),
        ],
    )


def result(status, nano, text="", incoming=0, outgoing=0):
    return dict(
        status=status,
        text=text,
        input_tokens=incoming,
        output_tokens=outgoing,
        nano=nano,
    )


class TransportTests(unittest.TestCase):
    def setUp(self):
        self.tls = self.enterContext(patch("ssl.SSLContext"))
        self.connect = self.enterContext(patch("http.client.HTTPSConnection"))
        self.line = self.connect.return_value
        self.response = self.line.getresponse.return_value
        self.response.length = None
        self.held = api.reserve(LUNA, PROMPT)

    def ask(self, body, model=LUNA, status=200):
        self.response.status = status
        raw = body if type(body) is bytes else json.dumps(body).encode()
        self.response.read.side_effect = lambda limit: raw[:limit]
        key = CLAUDE_KEY if model.startswith("claude") else OPENAI_KEY
        return api.send(model, PROMPT, key, 13.5)

    def check_post(self, host, path, body, key_header, key, write_rate, output_rate):
        self.tls.assert_called_once_with(ssl.PROTOCOL_TLS_CLIENT)
        self.tls.return_value.load_default_certs.assert_called_once_with()
        self.connect.assert_called_once_with(
            host, context=self.tls.return_value, timeout=13.5
        )
        self.line.request.assert_called_once()
        self.line.close.assert_called_once()
        self.line.set_debuglevel.assert_called_once_with(0)
        request = self.line.request.call_args
        self.assertEqual(request.args, ("POST", path))
        wire = request.kwargs["body"]
        self.assertEqual(json.loads(wire), body)
        self.assertIn(PROMPT[-6:].encode(), wire)
        self.assertNotIn(key.encode(), wire)
        headers = {k.lower(): v for k, v in request.kwargs["headers"].items()}
        self.assertEqual(headers[key_header], key)
        self.assertEqual(headers["content-type"], "application/json")
        self.assertEqual(
            api.reserve(body["model"], PROMPT),
            (len(wire) + 4096) * write_rate + 1024 * output_rate,
        )
        return headers

    def test_openai_request_and_billing(self):
        self.assertEqual(
            self.ask(openai()), result("ok", 120 * 125 + 20 * 500, ACTION, 120, 20)
        )
        body = dict(
            model=LUNA,
            input=PROMPT,
            store=False,
            service_tier="default",
            max_output_tokens=1024,
        )
        headers = self.check_post(
            "api.openai.com",
            "/v1/responses",
            body,
            "authorization",
            "Bearer " + OPENAI_KEY,
            125,
            500,
        )
        self.assertNotIn("x-api-key", headers)

    def test_claude_request_and_billing(self):
        self.assertEqual(
            self.ask(claude(), HAIKU),
            result("ok", 90 * 100 + 10 * 125 + 20 * 10 + 20 * 500, ACTION, 120, 20),
        )
        body = dict(
            model=HAIKU, messages=[dict(role="user", content=PROMPT)], max_tokens=1024
        )
        headers = self.check_post(
            "api.anthropic.com", "/v1/messages", body, "x-api-key", CLAUDE_KEY, 125, 500
        )
        self.assertEqual(headers["anthropic-version"], "2026-10-21")
        self.assertNotIn("authorization", headers)

    def test_all_models_and_prices(self):
        self.assertEqual(set(api.MODELS), {LUNA, TERRA, SOL, HAIKU, SONNET, OPUS})
        for model, cost in [
            (TERRA, 120 * 1250 + 20 * 5000),
            (SOL, 120 * 2500 + 20 * 10000),
            (SONNET, 90 * 2000 + 10 * 2500 + 20 * 100 + 20 * 10000),
            (OPUS, 90 * 4000 + 10 * 5000 + 20 * 200 + 20 * 20000),
        ]:
            with self.subTest(model=model):
                body = openai(model) if model.startswith("gpt") else claude(model)
                body["model"] = model
                self.assertEqual(
                    self.ask(body, model), result("ok", cost, ACTION, 120, 20)
                )
                self.assertGreater(api.reserve(model, PROMPT), cost)

    def test_bad_inputs_never_connect(self):
        for model, prompt in [
            ("unlisted", PROMPT),
            ([], PROMPT),
            (LUNA, 0),
            (LUNA, " "),
            (LUNA, "x" * 65536),
            (LUNA, "—" * 30000),
            (LUNA, "\ud800"),
        ]:
            with self.assertRaises(ValueError):
                api.reserve(model, prompt)
            self.assertEqual(
                api.send(model, prompt, OPENAI_KEY, 20), result("error", 0)
            )
        for key in (None, "", "bad key", "bad\r\nheader", "é", "x" * 10000, CLAUDE_KEY):
            self.assertEqual(api.send(LUNA, PROMPT, key, 20), result("error", 0))
        self.assertEqual(api.send(HAIKU, PROMPT, OPENAI_KEY, 20), result("error", 0))
        self.assertEqual(api.send(LUNA, OPENAI_KEY, OPENAI_KEY, 20), result("error", 0))
        for timeout in (-1, 0, True, None, 601, float("inf"), float("nan")):
            self.assertEqual(
                api.send(LUNA, PROMPT, OPENAI_KEY, timeout), result("error", 0)
            )
        self.connect.assert_not_called()

    def test_errors_do_not_leak_or_retry(self):
        console = io.StringIO()
        for error, status in [
            (TimeoutError(OPENAI_KEY), "timeout"),
            (OSError(OPENAI_KEY), "error"),
            (RuntimeError(OPENAI_KEY), "error"),
            (http.client.HTTPException(OPENAI_KEY), "error"),
        ]:
            self.line.reset_mock()
            self.line.getresponse.side_effect = error
            with redirect_stdout(console), redirect_stderr(console):
                self.assertEqual(self.ask(openai()), result(status, self.held))
            self.line.request.assert_called_once()
            self.line.close.assert_called_once()
        self.assertEqual(console.getvalue(), "")

    def test_partial_http_body_is_not_a_completed_response(self):
        self.response.length = 7
        self.assertEqual(self.ask(openai()), result("error", self.held))
        self.line.close.assert_called_once()

    def test_incomplete_message_or_non_assistant_output_is_not_a_decision(self):
        for extra in [dict(status="incomplete"), dict(role="user")]:
            body = openai()
            body["output"][1].update(extra)
            self.assertEqual(self.ask(body), result("error", 25000, "", 120, 20))

    def test_redirects_rejections_and_unconfirmed_cost(self):
        for code in (301, 307, 400, 401, 403, 404, 408, 429, 500, 529):
            self.line.reset_mock()
            amount = 0 if code in (400, 401, 403, 404, 429) else self.held
            self.assertEqual(
                self.ask(dict(error=OPENAI_KEY), status=code),
                result(f"http_{code}", amount),
            )
            self.line.request.assert_called_once()
            self.line.close.assert_called_once()

    def test_failures_with_reported_usage_are_billed(self):
        billed = result("error", 25000, "", 120, 20)
        for extra in [
            dict(status="failed"),
            dict(error={"message": OPENAI_KEY}),
            dict(output=[]),
            dict(output=[{"type": "function_call"}]),
            dict(status="incomplete", incomplete_details={"reason": "content_filter"}),
        ]:
            self.assertEqual(self.ask(openai() | extra), billed)
        self.assertEqual(
            self.ask(dict(usage=openai()["usage"]), status=400),
            billed | {"status": "http_400"},
        )
        body = openai()
        body["output"][1]["content"][0]["text"] = OPENAI_KEY
        self.assertEqual(self.ask(body), billed)

    def test_truncated_answers_and_claude_refusal_never_release_partial_text(self):
        body = openai() | dict(
            status="incomplete", incomplete_details={"reason": "max_output_tokens"}
        )
        self.assertEqual(self.ask(body), result("truncated", 25000, "", 120, 20))
        for stop, status in [
            ("max_tokens", "truncated"),
            ("refusal", "error"),
            ("tool_use", "error"),
        ]:
            self.assertEqual(
                self.ask(claude() | dict(stop_reason=stop), HAIKU),
                result(status, 20450, "", 120, 20),
            )

    def test_untrusted_response_retains_reservation(self):
        for body in [
            b"{}",
            b"[]",
            b'{"usage":{},"usage":{}}',
            b"\xff",
            b"[" * 1500 + b"]" * 1500,
            openai() | dict(model=TERRA),
            openai() | dict(service_tier="priority"),
            openai() | dict(extra="x" * 1_100_000),
        ]:
            self.assertEqual(self.ask(body), result("error", self.held))
        for wrong in (
            True,
            -1,
            None,
            120.0,
            "120",
            float("nan"),
            float("inf"),
            10**100,
        ):
            body = openai()
            body["usage"]["input_tokens"] = wrong
            self.assertEqual(self.ask(body), result("error", self.held))
        for model, body, field in [
            (LUNA, openai(), "total_tokens"),
            (HAIKU, claude(), "cache_read_input_tokens"),
        ]:
            body["usage"][field] = -1
            self.assertEqual(
                self.ask(body, model), result("error", api.reserve(model, PROMPT))
            )

    def test_usage_overrun_cannot_reduce_the_reservation(self):
        body = openai() | dict(usage=dict(input_tokens=70000, output_tokens=1025))
        self.assertEqual(
            self.ask(body), result("error", 70000 * 125 + 1025 * 500, "", 70000, 1025)
        )
        body = claude() | dict(usage=dict(input_tokens=100001, output_tokens=20))
        self.assertEqual(
            self.ask(body, HAIKU),
            result("error", 5 * (100001 * 100 + 20 * 500), "", 100001, 20),
        )
