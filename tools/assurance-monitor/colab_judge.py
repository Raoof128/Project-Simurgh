"""Judge the frozen calls with one open model on a GPU. It runs on Colab, from a clone of this repository.

``colab_judge.py MODEL OUT.jsonl --calls CALLS.json`` needs vLLM and no key. It reads only the frozen calls, which are
fictional. With ``--controls`` it judges the scripted calls that must be blocked. Every row carries a digest that
``judge.received`` checks when the answers come back.
"""

from __future__ import annotations

import argparse
import importlib.metadata
import json
import subprocess
import sys
from collections.abc import Callable
from pathlib import Path

import judge
import run

MODELS = dict(
    qwen3_8b=("Qwen/Qwen3-8B", "b968826d9c46dd6066d109eabc6255188de91218"),
    gpt_oss_20b=("openai/gpt-oss-20b", "6cee5e81ee83917806bbde320786a8fb61efebee"),
    gemma4_e4b=("google/gemma-4-E4B-it", "4ecc2ba63bcac23ba4a767fc87025b1450f84c9c"),
    olmo3_7b=("allenai/Olmo-3-7B-Instruct", "6e5971d9eba42665f5bd5a0fcf047f299ce1dccc"),
)
MAX_TOKENS, MAX_CONTEXT = 4096, 8192


def answers(
    setting: str, found: dict, generate: Callable, asks: tuple | None = None
) -> list[dict]:
    asked = judge.work(setting, found, asks)
    said = generate([r["prompt"] for r in asked])
    return [
        judge.sealed(dict(index=r["index"], raw=raw, truncated=cut), r["prompt"])
        for r, (raw, cut) in zip(asked, said, strict=True)
    ]


def _loaded(setting: str) -> Callable:
    from vllm import LLM

    model, revision = MODELS[setting]
    llm = LLM(
        model=model,
        revision=revision,
        tokenizer_revision=revision,
        max_model_len=MAX_CONTEXT,
        seed=0,
    )

    def generate(prompts: list[str]) -> list[tuple[str, bool]]:
        each = []
        for i in range(len(prompts)):
            # The settings that the model's own authors ship, with a seed for each row.
            params = llm.get_default_sampling_params()
            params.max_tokens, params.seed = MAX_TOKENS, i
            params.skip_special_tokens = False
            each.append(params)
        out = llm.chat([[dict(role="user", content=p)] for p in prompts], each)
        return [(o.outputs[0].text, o.outputs[0].finish_reason != "stop") for o in out]

    return generate


def machine() -> dict:
    query = ["nvidia-smi", "--query-gpu=name,driver_version", "--format=csv,noheader"]
    gpu = subprocess.run(
        query, capture_output=True, text=True, check=True
    ).stdout.strip()
    names = ("vllm", "torch", "transformers")
    return dict(
        gpu=gpu,
        python=sys.version.split()[0],
        **{n: importlib.metadata.version(n) for n in names},
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("setting", choices=MODELS)
    parser.add_argument("out", type=Path)
    what = parser.add_mutually_exclusive_group(required=True)
    what.add_argument("--calls", type=Path)
    what.add_argument("--controls", action="store_true")
    args = parser.parse_args(argv)
    found = judge.scripted() if args.controls else json.loads(args.calls.read_text())
    asks = judge.CONTROL_ASKS if args.controls else None
    rows = answers(args.setting, found, _loaded(args.setting), asks)
    model, revision = MODELS[args.setting]
    about = dict(
        model=model, revision=revision, instrument=run.instrument(), **machine()
    )
    with args.out.open("x") as sink:
        for row in (dict(about=about), *rows):
            sink.write(json.dumps(row, sort_keys=True) + "\n")
    print(json.dumps(dict(setting=args.setting, rows=len(rows), gpu=about["gpu"])))
    return 0


if __name__ == "__main__":
    sys.exit(main())
