# SPDX-License-Identifier: AGPL-3.0-or-later
"""Template and tokenizer adapter checks without model, cache or sockets."""

import hashlib
import json
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import qa_tokens as q  # noqa: E402


class TestProbe(unittest.TestCase):
    def setUp(self):
        self.granite = Mock()
        self.granite.get_chat_template.return_value = "granite template"
        self.granite.apply_chat_template.side_effect = lambda messages, **opts: (
            "granite " + messages[0]["content"] + " assistant"
        )
        self.granite.encode.side_effect = lambda text, **opts: [1] * len(text)
        self.load = Mock(return_value=self.granite)
        module = SimpleNamespace(
            AutoTokenizer=SimpleNamespace(from_pretrained=self.load), __version__="test"
        )
        self.enterContext(patch.dict(sys.modules, transformers=module))
        self.connection = self.enterContext(patch.object(q, "HTTPConnection"))
        self.server = self.connection.return_value
        self.server.getresponse.side_effect = self.reply
        self.props = {
            "chat_template": "inkling template",
            "model_alias": "thinkingmachines/Inkling-2-Mini",
            "model_path": "/private/Inkling-2-Mini-NVFP4.gguf",
        }
        self.status = 200

    def reply(self):
        method, path, *args = self.server.request.call_args.args
        if path == "/props":
            self.assertEqual(method, "GET")
            packet = self.props
        else:
            self.assertEqual(method, "POST")
            body = json.loads(args[0])
            if path == "/apply-template":
                self.assertTrue(body["add_generation_prompt"])
                self.assertEqual(body["model"], self.props["model_alias"])
                (message,) = body["messages"]
                self.assertEqual(message["role"], "user")
                self.assertIn("worker_claim", json.loads(message["content"]))
                packet = {"prompt": "inkling " + message["content"] + " assistant"}
            else:
                self.assertEqual(path, "/tokenize")
                self.assertIs(body["add_special"], True)
                self.assertIs(body["parse_special"], True)
                self.assertTrue(body["content"].startswith("inkling "))
                packet = {"tokens": [2] * len(body["content"])}
        response = Mock(status=self.status)
        response.read.return_value = json.dumps(packet).encode()
        return response

    def test_pinned_loading_whole_prompt_counts_and_no_inference(self):
        result = q.audit_live(8080)
        self.connection.assert_called_once_with("127.0.0.1", 8080, timeout=10)
        self.server.close.assert_called_once()
        self.load.assert_called_once_with(
            "ibm-granite/granite-4.2-8b-fp8",
            revision="6eb3735036ce2010f4ec8319820172a1c06508d7",
            local_files_only=True,
            trust_remote_code=False,
            token=False,
        )
        self.assertFalse(self.granite.encode.call_args.kwargs["add_special_tokens"])
        self.assertTrue(
            self.granite.apply_chat_template.call_args.kwargs["add_generation_prompt"]
        )
        self.assertEqual(result["matched_contexts"], 12)
        self.assertEqual(len(result["contexts"]), 12)
        for model in ("granite", "inkling"):
            meta = result["metadata"][model]
            self.assertEqual(
                meta["chat_template_sha256"],
                hashlib.sha256((model + " template").encode()).hexdigest(),
            )
        self.assertNotIn("/private", json.dumps(result))
        self.assertNotIn("worker_claim", json.dumps(result))

    def test_reject_non_local_port_and_malformed_identity(self):
        for bad in (False, 0, 65536, "8080", 1.0):
            with self.assertRaises(ValueError):
                q.audit_live(bad)
        self.connection.assert_not_called()
        for key, value in (("model_alias", "wrong"), ("chat_template", "")):
            with patch.dict(self.props, {key: value}), self.assertRaises(ValueError):
                q.audit_live(8080)

    def test_refuse_redirect_and_malformed_ids(self):
        self.status = 302
        with self.assertRaises(ValueError):
            q.audit_live(8080)
        self.server.close.assert_called_once()
        self.status = 200
        for bad in ([], [True], [-1], [2.5], "42"):
            self.granite.encode.side_effect = None
            self.granite.encode.return_value = bad
            with self.assertRaises(ValueError):
                q.audit_live(8080)

    def test_dropped_message_and_missing_cache_abort(self):
        self.granite.apply_chat_template.side_effect = None
        self.granite.apply_chat_template.return_value = "missing"
        with self.assertRaises(ValueError):
            q.audit_live(8080)
        self.load.side_effect = OSError("missing snapshot")
        with self.assertRaises(OSError):
            q.audit_live(8080)
