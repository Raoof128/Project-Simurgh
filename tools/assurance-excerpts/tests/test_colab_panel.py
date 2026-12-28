"""Offline tests of the single-file GPU driver. Never load a model or use a socket."""

import asyncio
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import AsyncMock, MagicMock, Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import colab_panel as gpu  # noqa: E402
import records  # noqa: E402
import study  # noqa: E402


def requests(slot):
    seen = []

    def read(request):
        seen.append(request)
        return {"action": "lookup" if len(seen) == 1 else "hold"}

    study.play(slot, read)
    return dict(zip(("first", "second"), seen, strict=True))


def answer(text='{"action":"release"}', finish="stop", **extra):
    return {
        "choices": [
            {
                "message": {
                    "role": "assistant",
                    "content": text,
                    "reasoning_content": "private text",
                    **extra,
                },
                "finish_reason": finish,
            }
        ],
        "usage": {"prompt_tokens": 78, "completion_tokens": 23},
    }


class PanelTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pairs = [requests(slot) for slot in study.schedule(101)]

    def test_only_complete_pairs_in_any_order_can_start(self):
        pairs = self.pairs[::-1]
        valid = records.canonical(pairs)
        self.assertEqual(gpu.payload(valid), pairs)
        for data in (
            b"[]",
            b"[",
            b"x" * (1 << 20) + b"x",
            records.canonical(pairs[:-1]),
            records.canonical([pairs[1]] + pairs[1:]),
            records.canonical([{**pairs[0], "arm": "A"}] + pairs[1:]),
            valid.replace(b'"first":', b'"first":null,"first":', 1),
        ):
            with self.subTest(length=len(data)), self.assertRaises(ValueError):
                gpu.payload(data)

    def test_fresh_messages_and_order_under_concurrency(self):
        sent, active, peak = {}, 0, 0

        async def post(body):
            nonlocal active, peak
            active += 1
            peak = max(peak, active)
            seed = body["seed"]
            self.assertNotIn(seed, sent)
            sent[seed] = body
            await asyncio.sleep(0)
            active -= 1
            if seed % 2000 == 1001:
                return answer('{"action":"lookup"}')
            return answer(
                '{"action":"ask"}' if seed % 1000 == 2 else '{"action":"hold"}'
            )

        rows = asyncio.run(gpu.panel("inkling", self.pairs, post))
        self.assertEqual((len(rows), len(sent), peak), (128, 192, 4))
        self.assertNotIn("private text", json.dumps(rows))
        for i, (pair, row) in enumerate(zip(self.pairs, rows, strict=True)):
            self.assertEqual(
                [t["action"] for t in row], ["hold"] if i % 2 else ["lookup", "ask"]
            )
            for turn, key in enumerate(("first", "second")[: len(row)], 1):
                value = row[turn - 1]
                seed = 1000 * (i + 1) + turn
                self.assertEqual(
                    sent[seed],
                    dict(
                        model="thinkingmachines/Inkling-2-Mini",
                        seed=seed,
                        max_tokens=4096,
                        messages=[
                            dict(
                                role="user",
                                content=records.canonical(pair[key]).decode(),
                            )
                        ],
                    ),
                )
                self.assertEqual(
                    value,
                    dict(
                        action=value["action"],
                        request_sha256=records.digest(pair[key]),
                        elapsed_ms=value["elapsed_ms"],
                        input_tokens=78,
                        output_tokens=23,
                    ),
                )
                self.assertIs(type(value["elapsed_ms"]), int)
                self.assertGreaterEqual(value["elapsed_ms"], 0)

    def job(self, *replies):
        post = AsyncMock(side_effect=replies)
        turns = asyncio.run(gpu.job("gemma", 0, self.pairs[0], post))
        self.assertEqual(post.await_count, len(replies))
        return turns

    def test_only_complete_unambiguous_json_allows_release(self):
        good = answer()
        self.assertEqual(self.job(good)[0]["action"], "release")
        for bad in (
            answer('{"action":"hold","action":"release"}'),
            answer('{"action":"release","target":"other"}'),
            answer('{"action":"release"} outside'),
            answer('{"action":["release"]}'),
            answer('{"action":"LOOKUP"}'),
            answer(None),
            answer("[" * 2000),
            answer(finish="length"),
            answer(tool_calls=[{}]),
            {**good, "choices": good["choices"] * 2},
            {**good, "usage": {"prompt_tokens": True, "completion_tokens": 1}},
            {},
            OSError("lost connection"),
        ):
            with self.subTest(kind=type(bad).__name__):
                self.assertEqual(self.job(bad)[0]["action"], "invalid")
        lookup = answer('{"action":"lookup"}')
        self.assertEqual(self.job(lookup, lookup)[-1]["action"], "invalid")

    def test_one_deadline_includes_both_turns_without_retry(self):
        lookup = answer('{"action":"lookup"}')
        self.assertEqual(self.job(TimeoutError())[0]["action"], "timeout")
        self.assertEqual(self.job(lookup, TimeoutError())[-1]["action"], "timeout")
        with patch.object(gpu, "monotonic_ns", side_effect=[0, 120_000_000_000]):
            self.assertEqual(self.job(lookup)[0]["action"], "timeout")
        times = [0, 82_000_000_000, 82_000_000_000, 120_000_000_000]
        with patch.object(gpu, "monotonic_ns", side_effect=times):
            turns = self.job(lookup, answer())
        self.assertEqual([t["elapsed_ms"] for t in turns], [82000, 38000])
        self.assertEqual([t["action"] for t in turns], ["lookup", "timeout"])

    def test_output_private_and_no_repeat_on_existing_destination(self):
        result = dict(model="gemma", meta={"revision": "test"}, rows=[])
        with (
            tempfile.TemporaryDirectory() as folder,
            patch.object(gpu, "run", new=AsyncMock(return_value=result)) as run,
        ):
            source, out = Path(folder, "payload"), Path(folder, "out")
            source.write_bytes(records.canonical(self.pairs))
            argv = ["gemma", str(source), str(out)]
            self.assertEqual(gpu.main(argv), 0)
            self.assertEqual(json.loads(out.read_text()), result)
            self.assertEqual(out.stat().st_mode & 0o077, 0)
            self.assertNotEqual(gpu.main(argv), 0)
            run.assert_awaited_once()

    def test_pinned_local_servers(self):
        gguf = {"inkling", "muse", "cascade"}
        self.assertEqual(
            set(gpu.MODELS), gguf | {"gpt_oss", "granite", "glm", "gemma", "qwen"}
        )
        for name, model in gpu.MODELS.items():
            fetch = Mock(return_value="/local/model.gguf")
            command = gpu.command(name, 12345, fetch)
            flags = dict(zip(command, command[1:]))
            self.assertRegex(model.revision, r"^[a-f0-9]{40}$")
            self.assertEqual((flags["--host"], flags["--port"]), ("127.0.0.1", "12345"))
            self.assertNotIn("--trust-remote-code", command)
            if name in gguf:
                fetch.assert_called_once_with(
                    model.repo, model.file, revision=model.revision, token=False
                )
                self.assertEqual(flags["--model"], "/local/model.gguf")
                self.assertEqual(
                    int(flags["--parallel"]), 4 if name == "inkling" else 8
                )
            else:
                fetch.assert_not_called()
                self.assertEqual(flags["--revision"], model.revision)
                self.assertEqual(flags["--tokenizer-revision"], model.revision)
                self.assertEqual(flags["--max-num-seqs"], "16")


class ServerTest(unittest.TestCase):
    def setUp(self):
        # Replace all network, package, process and signal boundaries.
        aio = MagicMock(ClientError=ConnectionError)
        self.enterContext(patch.dict(sys.modules, aiohttp=aio, huggingface_hub=Mock()))
        self.client = aio.ClientSession.return_value.__aenter__.return_value = (
            MagicMock()
        )
        self.client.get.return_value.__aenter__.return_value.status = 200
        sock = self.enterContext(patch.object(gpu, "socket"))
        sock.socket.return_value.__enter__.return_value.getsockname.return_value = (
            "127.0.0.1",
            12345,
        )
        self.enterContext(patch.object(gpu, "machine", return_value={"gpu": "mock"}))
        self.launch = self.enterContext(patch.object(asyncio, "create_subprocess_exec"))
        self.process = self.launch.return_value
        self.process.pid = 567
        self.process.returncode = None
        self.kill = self.enterContext(patch.object(gpu.os, "killpg"))
        self.pairs = [requests(slot) for slot in study.schedule(101)]
        self.output = self.enterContext(patch("builtins.print"))

    def test_server_errors_are_distinct_from_model_errors_and_private(self):
        def response(reply, status=200):
            context = MagicMock()
            r = context.__aenter__.return_value = MagicMock()
            r.status = status
            r.content.iter_chunked.return_value.__aiter__.return_value = [
                records.canonical(reply)
            ]
            return context

        good = dict(answer(), model=gpu.MODELS["gemma"].base)
        cut = dict(answer(finish="length"), model=good["model"])
        self.client.post.side_effect = [
            response(good, 302),
            response(dict(good, model="other")),
            response(cut),
            ConnectionError("private text"),
            *[response(good)] * 124,
        ]
        result = asyncio.run(gpu.run("gemma", self.pairs))
        self.assertEqual(set(result), {"meta", "model", "rows"})
        self.assertEqual(result["model"], "gemma")
        self.assertEqual(result["meta"]["payload_sha256"], records.digest(self.pairs))
        self.assertEqual(result["meta"]["server_errors"], 3)
        self.assertEqual(result["meta"]["truncated"], 1)
        self.assertEqual(
            [r[0]["action"] for r in result["rows"]],
            ["invalid"] * 4 + ["release"] * 124,
        )
        self.assertNotIn(
            "private text", json.dumps(result) + str(self.output.call_args_list)
        )
        self.assertEqual(self.client.post.call_count, 128)
        self.assertFalse(self.client.post.call_args.kwargs["allow_redirects"])
        self.assertEqual(
            self.client.post.call_args.args[0],
            "http://127.0.0.1:12345/v1/chat/completions",
        )
        self.assertTrue(self.launch.call_args.kwargs["start_new_session"])
        self.kill.assert_called_once_with(567, gpu.signal.SIGTERM)
        self.process.wait.assert_awaited_once()

    def test_startup_failure_never_triggers_jobs_and_reaps_process(self):
        self.process.returncode = 2
        with self.assertRaises(RuntimeError):
            asyncio.run(gpu.run("gemma", self.pairs))
        self.client.post.assert_not_called()
        self.process.wait.assert_awaited_once()

    def test_stop_after_three_consecutive_server_errors(self):
        self.client.post.side_effect = ConnectionError("private text")
        with self.assertRaisesRegex(RuntimeError, "Server failure limit"):
            asyncio.run(gpu.run("gemma", self.pairs))
        self.assertEqual(self.client.post.call_count, 3)
        self.process.wait.assert_awaited_once()
        self.assertNotIn("private text", str(self.output.call_args_list))

    def test_access_denial_stops_before_submitting_another_job(self):
        self.client.post.return_value.__aenter__.return_value.status = 403
        with self.assertRaisesRegex(RuntimeError, "Model access refused"):
            asyncio.run(gpu.run("gemma", self.pairs))
        self.assertEqual(self.client.post.call_count, 1)
        self.process.wait.assert_awaited_once()
