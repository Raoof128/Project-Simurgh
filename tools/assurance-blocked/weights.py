"""Models with published weights for Phase 28, served on a rented card by vLLM or, for a model in one file, by llama.cpp.

The card gets a clone of this public repository and nothing else: no key, no ledger and no private file. Each model runs
with the sampling settings that its own authors ship.

    weights.py serve MODEL                      print the command that serves the model
    weights.py run MODEL PART FOLDER [N]        do a part of the study against the server on this machine
"""

from __future__ import annotations

import json
import sys
import urllib.request
from pathlib import Path

import study

PORT = 8000
# The longest prompt of a compacted job in practice had 8,049 tokens.
MAX_OUTPUT, MAX_CONTEXT = 4096, 32_768
AT_ONCE = 16


def _model(
    base: str,
    repo: str,
    revision: str,
    *flags: str,
    context: int = MAX_CONTEXT,
    at_once: int = AT_ONCE,
    file: str | None = None,
) -> dict:
    return dict(
        base=base,
        repo=repo,
        revision=revision,
        flags=flags,
        context=context,
        at_once=at_once,
        file=file,
    )


def _parsers(tool: str, reasoning: str | None = None) -> tuple[str, ...]:
    thinking = ("--reasoning-parser", reasoning) if reasoning else ()
    return ("--tool-call-parser", tool, *thinking)


# The versions that fit one card of 24 GB. Practice settles which of them load and are fast enough.
MODELS = dict(
    gpt_oss=_model(
        "openai/gpt-oss-20b",
        "openai/gpt-oss-20b",
        "6cee5e81ee83917806bbde320786a8fb61efebee",
        *_parsers("openai", "openai_gptoss"),
    ),
    gemma=_model(
        "google/gemma-4-26B-A4B-it",
        "cyankiwi/gemma-4-26B-A4B-it-AWQ-4bit",
        "5c5db8a7aeabb70b27923ef56536aa5343ecbb5b",
        *_parsers("gemma4", "gemma4"),
    ),
    muse=_model(
        "meta-models/Muse-Glimmer-1.5-30B",
        "meta-models/Muse-Glimmer-1.5-30B-GGUF",
        "916bf4e6737f6e99751310a7d4c569f21da516aa",
        # vLLM reads these three from the model's own settings. llama.cpp has other defaults.
        *("--temp", "1.0", "--top-p", "0.95", "--top-k", "64", "--min-p", "0"),
        context=24_576,
        at_once=8,
        file="Muse-Glimmer-1.5-30B-INT4-Q4_K.gguf",
    ),
    qwen=_model(
        "Qwen/Qwen3.8-27B",
        "RedHatAI/Qwen3.8-27B-INT4",
        "23af0959d2c3a48290e57392f450dfcdce98246f",
        *_parsers("qwen3_xml", "qwen3"),
        "--language-model-only",
    ),
    nemotron=_model(
        "nvidia/NVIDIA-Nemotron-3.5-Lightning-30B-A3B-BF16",
        "useful-quants/NVIDIA-Nemotron-3.5-Lightning-30B-A3B-W4A16",
        "cc977f002c7a396da87dc34c7bb4e5cdba710e24",
        *_parsers("qwen3_coder", "nemotron_v3"),
    ),
    glm=_model(
        "zai-org/GLM-4.7-Flash",
        "cyankiwi/GLM-4.7-Flash-AWQ-4bit",
        "f2af2359081b56d020f550c3314a54669301979c",
        *_parsers("glm47", "glm45"),
        context=24_576,
    ),
    granite=_model(
        "ibm-granite/granite-4.2-8b",
        "ibm-granite/granite-4.2-8b-fp8",
        "6eb3735036ce2010f4ec8319820172a1c06508d7",
        *_parsers("qwen3_coder", "granite_thinking_parser"),
    ),
    inkling=_model(
        "thinkingmachines/Inkling-2-Mini",
        "ggml-org/Inkling-2-Mini-GGUF",
        "0bdc580634ceac4c4d921f452777bf44228de9af",
        # The authors ship a temperature and nothing else, so the other three are switched off.
        *("--temp", "1.0", "--top-p", "1.0", "--top-k", "0", "--min-p", "0"),
        context=20_480,
        at_once=4,
        file="Inkling-2-Mini-NVFP4.gguf",
    ),
    cascade=_model(
        "nvidia/Nemotron-Labs-Cascade-3-30B-A3B",
        "bartowski/Nemotron-Labs-Cascade-3-30B-A3B-GGUF",
        "c7f1d2f6a84bee199e8f31f2d7ae92b308beb1f5",
        # NVIDIA's own settings. Its top-k of -1 means "off", which is 0 here.
        *("--temp", "1.0", "--top-p", "0.95", "--top-k", "0", "--min-p", "0"),
        context=24_576,
        at_once=8,
        file="Nemotron-Labs-Cascade-3-30B-A3B-Q4_0.gguf",
    ),
)
# The one replacement that the plan allows a company whose first model could not do the job in practice.
REPLACES = dict(cascade="nemotron")


def command(name: str, path: str | None = None) -> list[str]:
    """The line that starts the server. A model that is one file runs on llama.cpp and needs the ``path`` to it."""
    m = MODELS[name]
    if m["file"]:
        if not path:
            raise ValueError(f"{name} needs the path to {m['file']}")
        return [
            "llama-server", "--model", path, "--alias", m["base"], "--host", "127.0.0.1", "--port", str(PORT),
            "--ctx-size", str(m["context"] * m["at_once"]), "--parallel", str(m["at_once"]), "--n-gpu-layers", "999",
            "--jinja", *m["flags"],
        ]  # fmt: skip
    return [
        "vllm", "serve", m["repo"], "--revision", m["revision"], "--tokenizer-revision", m["revision"],
        "--served-model-name", m["base"], "--host", "127.0.0.1", "--port", str(PORT),
        "--max-model-len", str(m["context"]), "--max-num-seqs", str(m["at_once"]), "--gpu-memory-utilization", "0.96",
        "--enable-prefix-caching", "--enable-auto-tool-choice", "--exclude-tools-when-tool-choice-none", *m["flags"],
    ]  # fmt: skip


def _arguments(raw: object) -> dict | None:
    try:
        got = json.loads(raw)
    except (TypeError, ValueError):
        return None
    return got if type(got) is dict else None


class Served:
    """One job against the chat API of a server on this machine."""

    def __init__(self, model: str, row: dict, post, strip: bool = False):
        # ``strip`` leaves the tools out of a request that may not call one. vLLM does that itself with a flag.
        self.model, self.post, self.strip = model, post, strip
        # Its own seed for each job and turn, so that two runs of a task are two draws.
        self.seed = 1000 * (row["index"] + 1)

    def __call__(
        self, system: str, tools: list[dict], messages: list[dict], call: bool
    ) -> dict:
        turns = [dict(role="system", content=system)]
        for m in messages:
            if m["role"] == "assistant":
                turns.append(m["keep"])
                continue
            turns += [
                dict(role="tool", tool_call_id=r["id"], content=r["text"])
                for r in m.get("results", [])
            ]
            if m.get("text"):
                turns.append(dict(role="user", content=m["text"]))
        self.seed += 1
        body = dict(
            model=self.model,
            messages=turns,
            tools=[dict(type="function", function=t) for t in tools],
            tool_choice="auto" if call else "none",
            max_tokens=MAX_OUTPUT,
            seed=self.seed,
        )
        if self.strip and not call:
            del body["tools"], body["tool_choice"]
        got = self.post(body)
        choice = got["choices"][0]
        said = choice["message"]
        field = "reasoning" if said.get("reasoning") else "reasoning_content"
        thought = said.get(field) or ""
        calls, back = [], []
        for c in said.get("tool_calls") or []:
            name, args = c["function"]["name"], _arguments(c["function"]["arguments"])
            calls.append(dict(id=c["id"], name=name, args=args))
            back.append(
                dict(
                    id=c["id"],
                    type="function",
                    function=dict(name=name, arguments=json.dumps(args or {})),
                )
            )
        keep = dict(role="assistant", content=said.get("content") or "")
        keep |= dict(tool_calls=back) if back else {}
        keep |= {field: thought} if thought else {}
        usage = got["usage"]
        return dict(
            text=said.get("content") or "",
            calls=calls,
            thought=thought,
            keep=keep,
            usage=dict(
                input_tokens=usage["prompt_tokens"],
                output_tokens=usage["completion_tokens"],
            ),
            cut=choice["finish_reason"] == "length",
        )


def post(body: dict) -> dict:
    ask = urllib.request.Request(
        f"http://127.0.0.1:{PORT}/v1/chat/completions",
        json.dumps(body).encode(),
        {"content-type": "application/json"},
    )
    with urllib.request.urlopen(ask, timeout=900) as answer:
        return json.load(answer)


def main(argv: list[str]) -> int:
    if len(argv) == 2 and argv[0] == "serve" and argv[1] in MODELS:
        print(" ".join(command(argv[1], MODELS[argv[1]]["file"])))
        return 0
    if len(argv) in (4, 5) and argv[0] == "run" and argv[1] in MODELS:
        name, part, folder = argv[1], argv[2], Path(argv[3])
        base = MODELS[name]["base"]
        rows = study.plan(part, base)[: int(argv[4]) if len(argv) == 5 else None]
        folder.mkdir(parents=True, exist_ok=True)
        study.keeper.AT_ONCE = MODELS[name]["at_once"]
        strip = bool(MODELS[name]["file"])
        study.run(
            folder, f"{part}.{name}", rows, lambda row: Served(base, row, post, strip)
        )
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
