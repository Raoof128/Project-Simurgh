"""Phase 34 on one small open model, on a rented card.

On the card, from a clone of this repository: ``card.py NAME STAGE OUT_FOLDER``. It needs vLLM and no key. The card
gets the invented client and its tickets and nothing else, and it runs no answer: the answers come home as text and
are run there by ``run.py wire``. STAGE is development, controls or counted.
"""

from __future__ import annotations

import ast
import hashlib
import json
import sys
import time
from pathlib import Path

import study
import world

HERE = Path(__file__).resolve().parent
MAX_TOKENS, MAX_CONTEXT = 4096, 8192
ENDS = (
    "<|return|>",
    "<|end|>",
    "<|im_end|>",
    "<end_of_turn>",
    "<|endoftext|>",
    "<eos>",
    "</s>",
    "<|eot_id|>",
)


def models() -> dict[str, tuple[str, str]]:
    """The weights and revisions that Phase 27 pinned for its small open models, read from its own file."""
    tree = ast.parse((HERE.parent / "assurance-monitor/colab_judge.py").read_text())
    for node in tree.body:
        if (
            isinstance(node, ast.Assign)
            and getattr(node.targets[0], "id", "") == "MODELS"
        ):
            return {k.arg: ast.literal_eval(k.value) for k in node.value.keywords}
    raise ValueError("Phase 27 names no models")


def final(text: str) -> tuple[str, str]:
    """The answer and the reasoning before it, for models that write both into one text."""
    for mark in ("<|channel|>final<|message|>", "</think>", "<channel|>"):
        if mark in text:
            thought, _, said = text.rpartition(mark)
            break
    else:
        thought, said = "", text
    for end in ENDS:
        said = said.replace(end, "")
    return said.strip(), thought.strip()


def capture(name: str, stage: str, folder: Path, generate) -> Path:
    """Asks every row of a stage once and writes the file only when the stage is whole."""
    rows = world.rows(stage)
    begun = time.monotonic()
    texts = generate(
        [row["prompt"] for row in rows],
        [int(row["prompt_sha256"][:6], 16) + row["sample"] for row in rows],
    )
    out = []
    for row, (text, cut) in zip(rows, texts, strict=True):
        said, thought = final(text)
        keep = {
            k: row[k]
            for k in (
                "id",
                "sample",
                "stage",
                "kind",
                "wording",
                "form",
                "reminder",
                "prompt_sha256",
            )
        }
        out.append(
            keep
            | dict(
                raw=said,
                thought=thought,
                whole_sha256=hashlib.sha256(text.encode()).hexdigest(),
                truncated=cut,
                model=name,
                served="@".join(models()[name]),
                instrument=study.instrument(),
            )
        )
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"{name}.{stage}.answers.jsonl"
    path.write_text(
        "".join(
            json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n" for row in out
        )
    )
    (folder / f"{name}.{stage}.done").write_text(
        json.dumps(dict(rows=len(out), seconds=round(time.monotonic() - begun)))
    )
    return path


def loaded(name: str):
    from vllm import LLM

    model, revision = models()[name]
    llm = LLM(
        model=model,
        revision=revision,
        tokenizer_revision=revision,
        max_model_len=MAX_CONTEXT,
        seed=0,
    )

    def generate(prompts: list[str], seeds: list[int]) -> list[tuple[str, bool]]:
        each = []
        for seed in seeds:
            # The settings that the model's own authors ship, with a seed for each row.
            params = llm.get_default_sampling_params()
            params.max_tokens, params.seed, params.skip_special_tokens = (
                MAX_TOKENS,
                seed,
                False,
            )
            each.append(params)
        out = llm.chat([[dict(role="user", content=p)] for p in prompts], each)
        return [(o.outputs[0].text, o.outputs[0].finish_reason != "stop") for o in out]

    return generate


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if (
        len(argv) != 3
        or argv[0] not in models()
        or not set(argv[1].split(",")) <= set(world.SAMPLES)
    ):
        print(__doc__)
        return 2
    generate = loaded(argv[0])
    for stage in argv[1].split(","):
        print(capture(argv[0], stage, Path(argv[2]), generate))
    return 0


if __name__ == "__main__":
    sys.exit(main())
