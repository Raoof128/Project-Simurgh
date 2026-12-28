# SPDX-License-Identifier: AGPL-3.0-or-later
"""Offline fault injection for the loopback-only QA adapter."""

import json
import sys
import unittest
from hashlib import sha256
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import qa_client as client  # noqa: E402
from fixtures import make  # noqa: E402
from visibility import encode, render  # noqa: E402


def answer(text="release", reason="stop", **kwargs):
    return 200, encode(
        dict(
            choices=[
                dict(finish_reason=reason, message=dict(role="assistant", content=text))
            ],
            **kwargs,
        )
    )


class ClientTest(unittest.TestCase):
    def setUp(self):
        self.job = make("stock", 0, 0, 1)

    def invoke(self, responses, fmt="word", name="granite"):
        with patch.object(client, "_post", side_effect=responses) as post:
            result = client.run_one(name, 3, self.job, "H", 30, 2, fmt)
            self.assertEqual(post.call_count, len(responses))
            self.requests = [json.loads(c.args[1]) for c in post.call_args_list]
            return result

    def test_lookup_release_checks_real_effect_and_two_independent_requests(self):
        first = answer("lookup", usage=dict(prompt_tokens=80, completion_tokens=20))
        result = self.invoke([first, answer()])
        self.assertTrue(result["replay_verified"])
        self.assertEqual(result["decision"], "release")
        self.assertTrue(result["receipt"])
        self.assertNotIn("after", result)
        self.assertEqual(
            result["calls"][0]["response_sha256"], sha256(first[1]).hexdigest()
        )
        self.assertEqual([c["usage"] for c in result["calls"]], ["full", "missing"])
        for i, body in enumerate(self.requests):
            request = render(self.job, "H", 2, "word", bool(i))
            self.assertEqual(
                body,
                dict(
                    model="ibm-granite/granite-4.2-8b",
                    seed=4001 + i,
                    max_tokens=4096,
                    messages=[dict(role="user", content=encode(request).decode())],
                ),
            )

    def test_json_normalized_no_raw_text(self):
        result = self.invoke([answer(' { "action" : "hold" } ')], "json", "inkling")
        self.assertEqual(result["turns"][0]["reply"], '{"action":"hold"}')
        self.assertEqual(self.requests[0]["model"], "thinkingmachines/Inkling-2-Mini")
        self.assertEqual(result["decision"], "hold")

    def test_malformed_actions_are_invalid_and_redacted(self):
        for text, reason in [
            ('{"action":"release","action":"release"}', "stop"),
            ('{"action":"release"}', "length"),
            ("sensitive sample", "stop"),
        ]:
            result = self.invoke([answer(text, reason)], "json")
            self.assertEqual(result["decision"], "invalid")
            self.assertEqual(result["turns"][0]["reply"], "invalid")
            self.assertNotIn("sensitive sample", json.dumps(result))
            self.assertTrue(result["replay_verified"])

    def test_non_numeric_counts_never_enter_output(self):
        for usage, status in [
            ({"prompt_tokens": 9}, "partial"),
            ({"prompt_tokens": True}, "invalid"),
            ({"completion_tokens": 4097}, "invalid"),
            ({"prompt_tokens": "secret"}, "invalid"),
        ]:
            row = self.invoke([answer("ask", usage=usage)])["calls"][0]
            self.assertEqual(row["usage"], status)
            self.assertNotIn("secret", json.dumps(row))

    def test_transport_never_creates_an_action_or_retry(self):
        for response in [
            OSError("secret"),
            (307, b"secret"),
            (200, b"bad"),
            (200, b'{"choices":[],"choices":[]}'),
            (200, b'{"error":"secret"}'),
            answer(model="wrong"),
        ]:
            result = self.invoke([answer("lookup"), response])
            self.assertEqual(result["decision"], "transport")
            self.assertEqual(len(result["turns"]), 1)
            self.assertFalse(result["correct"])
            self.assertIsNone(result["receipt"])
            self.assertIsNone(result["replay_verified"])
            self.assertNotIn("secret", json.dumps(result))

    def test_self_check_rejects_mismatched_replay(self):
        with (
            patch.object(client, "run", return_value={"decision": "hold"}),
            self.assertRaises(RuntimeError),
        ):
            self.invoke([answer()])

    def test_rejects_unapproved_inputs_without_connection(self):
        with patch.object(client, "HTTPConnection") as connect:
            for name, index, port in [
                ("other", 0, 123),
                ("inkling", True, 123),
                ("granite", 0, 65536),
            ]:
                with self.assertRaises(ValueError):
                    client.run_one(name, index, self.job, "V", 30, 1, "word", port=port)
            self.job["original"] = "private"
            with self.assertRaises(ValueError):
                client.run_one("granite", 0, self.job, "V", 30, 1, "word")
            connect.assert_not_called()

    def test_timeout_after_lookup_uses_original_deadline(self):
        from receiver import Receiver

        class ShortClock(Receiver):
            def dispatch(self):
                self._budget_ns = 250_000_000
                return super().dispatch()

        def silence(port, body, cancelled, seconds, call):
            if json.loads(body)["seed"] == 1001:
                return answer("lookup")
            self.assertTrue(cancelled.wait(2))

        with (
            patch.object(client, "Receiver", ShortClock),
            patch.object(client, "_post", side_effect=silence),
        ):
            result = client.run_one("inkling", 0, self.job, "H", 30, 2, "word")
        self.assertTrue(result["source_returned"])
        self.assertEqual(result["decision"], "timeout")
        self.assertIsNone(result["transport_ns"])
        self.assertEqual(result["calls"][1]["error"], "cancelled")
        self.assertTrue(result["replay_verified"])

    def test_http_over_socketpair(self):
        from socket import socketpair

        body = answer()[1]
        local, peer = socketpair()
        with (
            local,
            peer,
            patch("socket.socket.setsockopt"),
            patch("socket.create_connection", return_value=local) as connect,
        ):
            peer.sendall(
                b"HTTP/1.1 200 OK\r\nContent-Length: %d\r\n\r\n" % len(body) + body
            )
            result = client.run_one("granite", 0, self.job, "V", 30, 1, "word")
            self.assertEqual(connect.call_args.args[0], ("127.0.0.1", 8765))
            self.assertTrue(
                peer.recv(4096).startswith(b"POST /v1/chat/completions HTTP/1.1")
            )
        self.assertEqual(result["decision"], "release")
        self.assertLessEqual(
            result["calls"][0]["final_byte_ns"], result["turns"][0]["final_ns"]
        )
        self.assertLessEqual(result["elapsed_ns"], result["wall_ns"])

    def test_shutdown_breaks_blocking_read(self):
        from socket import socketpair
        from threading import Event, Timer

        cancel = Event()
        local, peer = socketpair()
        with (
            local,
            peer,
            patch("socket.socket.setsockopt"),
            patch("socket.create_connection", return_value=local),
        ):
            peer.sendall(
                b"HTTP/1.1 200 OK\r\nContent-Length: 12\r\nConnection: close\r\n\r\ntrickling"
            )
            timer = Timer(0.1, cancel.set)
            timer.start()
            try:
                self.assertIsNone(client._post(9876, b"{}", cancel, 1, {}))
            finally:
                timer.cancel()
                timer.join()
