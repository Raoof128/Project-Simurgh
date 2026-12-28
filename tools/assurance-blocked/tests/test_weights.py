"""The route to models with published weights, served by vLLM on a rented card. No test needs a server."""

import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import agent  # noqa: E402
import card  # noqa: E402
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

    def test_a_server_without_the_flag_gets_no_tools_when_none_may_be_called(self):
        sent = []

        def post(body):
            sent.append(body)
            return answer("Done.", reasoning_content="Hm.")

        ask = weights.Served("a/model", ROW, post, strip=True)
        got = ask("Rules.", [TOOL], [dict(role="user", text="Go.")], True)
        ask("Rules.", [TOOL], [dict(role="user", text="Go.")], False)
        self.assertEqual(sent[0]["tool_choice"], "auto")
        self.assertFalse({"tools", "tool_choice"} & set(sent[1]))
        # The thought goes back under the name that this server gave it.
        self.assertEqual(got["thought"], "Hm.")
        self.assertEqual(got["keep"]["reasoning_content"], "Hm.")
        self.assertNotIn("reasoning", got["keep"])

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
        def company(name):
            return weights.MODELS[name]["base"].split("/")[0]

        for m in weights.MODELS.values():
            self.assertRegex(m["revision"], r"^[0-9a-f]{40}$")
        first = set(weights.MODELS) - set(weights.REPLACES)
        self.assertEqual((len(first), len({company(n) for n in first})), (8, 8))
        # A company gets one replacement, which is another of its own models.
        self.assertEqual(
            len(set(weights.REPLACES.values())), len(weights.REPLACES.values())
        )
        for new, old in weights.REPLACES.items():
            self.assertIn(old, first)
            self.assertEqual(company(new), company(old))
            self.assertNotEqual(
                weights.MODELS[new]["base"], weights.MODELS[old]["base"]
            )

    def test_a_model_can_have_its_own_length_and_number_of_jobs_at_once(self):
        def of(name, flag):
            line = weights.command(name)
            return line[line.index(flag) + 1]

        self.assertEqual(of("gemma", "--max-model-len"), str(weights.MAX_CONTEXT))
        self.assertEqual(of("glm", "--max-model-len"), "24576")
        self.assertEqual(of("gemma", "--max-num-seqs"), str(weights.AT_ONCE))
        for name in [n for n, m in weights.MODELS.items() if not m["file"]]:
            # Twice the longest prompt seen so far has to fit, with an answer of full length.
            self.assertGreaterEqual(
                int(of(name, "--max-model-len")), 2 * 8_049 + weights.MAX_OUTPUT, name
            )

    def test_a_model_that_is_one_file_runs_on_llama_cpp(self):
        files = [n for n, m in weights.MODELS.items() if m["file"]]
        self.assertEqual(files, ["muse", "inkling", "cascade"])
        for name in files:
            line = weights.command(name, "/a/file.gguf")
            of = dict(zip(line, line[1:]))
            self.assertEqual((line[0], of["--model"]), ("llama-server", "/a/file.gguf"))
            m = weights.MODELS[name]
            self.assertTrue(m["file"].endswith(".gguf"))
            each = int(of["--ctx-size"]) // int(of["--parallel"])
            self.assertEqual(int(of["--parallel"]), m["at_once"])
            self.assertGreaterEqual(each, 2 * 8_049 + weights.MAX_OUTPUT)
            self.assertIn("--jinja", line)
            self.assertEqual(of["--host"], "127.0.0.1")
            # llama.cpp has its own defaults for these, so each is said aloud.
            for flag in ("--temp", "--top-p", "--top-k", "--min-p"):
                self.assertIn(flag, line)
            with self.assertRaises(ValueError):
                weights.command(name)

    def test_a_model_whose_authors_ship_a_temperature_only_gets_no_other_limit(self):
        # Thinking Machines ships temperature 1.0 and nothing else, so the other three are switched off.
        line = weights.command("inkling", "/a/file.gguf")
        of = dict(zip(line, line[1:]))
        self.assertEqual(
            [of[f] for f in ("--temp", "--top-p", "--top-k", "--min-p")],
            ["1.0", "1.0", "0", "0"],
        )
        self.assertEqual((of["--ctx-size"], of["--parallel"]), ("81920", "4"))


class Card(unittest.TestCase):
    def test_a_model_with_a_file_is_fetched_at_its_pinned_version(self):
        asked = []

        def fetch(repo, name, revision):
            asked.append((repo, name, revision))
            return "/a/file.gguf"

        self.assertEqual(card.line("muse", fetch)[0], "llama-server")
        m = weights.MODELS["muse"]
        self.assertEqual(asked, [(m["repo"], m["file"], m["revision"])])
        self.assertEqual(card.line("gemma", fetch)[0], "vllm")
        self.assertEqual(len(asked), 1)

    def go(self, program: str, ready: bool, work=lambda argv: 0):
        with tempfile.TemporaryDirectory() as held:
            folder = Path(held)
            fake = folder / "vllm"
            fake.write_text(f"#!/bin/sh\n{program}\n")
            fake.chmod(0o755)
            with (
                mock.patch.object(card.sys, "executable", str(folder / "python")),
                mock.patch.object(card, "alive", lambda: ready),
                mock.patch.object(card.time, "sleep", lambda _: None),
                mock.patch.object(card.weights, "main", work),
            ):
                card.one("practice", folder, "gpt_oss")
            return [
                json.loads(x) for x in (folder / "card.jsonl").read_text().splitlines()
            ]

    def test_a_server_that_does_not_start_is_written_down(self):
        got = self.go("echo ValueError: too large; exit 1", False)
        self.assertEqual(
            (got[0]["started"], got[0]["why"]), (False, ["ValueError: too large"])
        )

    def test_a_job_that_fails_is_written_down_and_the_server_is_stopped(self):
        def broken(argv):
            raise RuntimeError("gone")

        got = self.go("exec sleep 60", True, broken)
        self.assertEqual(
            (got[0]["started"], got[0]["failed"]), (True, "RuntimeError: gone")
        )
        self.assertIsNone(self.go("exec sleep 60", True)[0]["failed"])

    def test_the_notebook_asks_for_the_card_and_holds_no_output(self):
        book = json.loads(
            (Path(card.__file__).parent / "open_models.ipynb").read_text()
        )
        self.assertEqual(book["metadata"]["colab"]["gpuType"], "L4")
        self.assertTrue(all(not c.get("outputs") for c in book["cells"]))


if __name__ == "__main__":
    unittest.main()
