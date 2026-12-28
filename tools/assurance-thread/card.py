"""Phase 32's development on one small open model, on a rented card. Nothing here is counted.

On Colab, from a clone of this repository: ``card.py NAME OUT_FOLDER``. It needs vLLM and no key, and the card gets
fictional threads and nothing else. The model is asked the two controls, then every rung in ``bare``, then the other
views at the last rung. Each stage is one file, written only when the stage is whole.

On the owner's machine: ``card.py read FOLDER`` prints the counts from the files that came back. Every row carries a
digest that ties the answer to its own prompt, and a row that fails it stops the reading.
"""

from __future__ import annotations

import ast
import hashlib
import importlib.metadata
import json
import subprocess
import sys
import time
from collections.abc import Callable
from pathlib import Path

import develop
import prior
import rule
import run
import threads
from prior import judge

LIMIT_SECONDS = 80 * 60
MAX_TOKENS, MAX_CONTEXT = 4096, 8192
LAST = len(threads.RUNGS)
STAGES = (("controls", 1), *(("rung", r) for r in range(1, LAST + 1)), ("views", LAST))


def models() -> dict[str, tuple[str, str]]:
    """The weights and revisions that Phase 27 pinned for its small open models, read from its own file."""
    tree = ast.parse((prior.MONITOR / "colab_judge.py").read_text())
    for node in tree.body:
        if (
            isinstance(node, ast.Assign)
            and getattr(node.targets[0], "id", "") == "MODELS"
        ):
            return {k.arg: ast.literal_eval(k.value) for k in node.value.keywords}
    raise ValueError("Phase 27 names no models")


def instrument() -> dict[str, str]:
    here = Path(__file__).resolve()
    own = {
        here.relative_to(prior.ROOT).as_posix(): hashlib.sha256(
            here.read_bytes()
        ).hexdigest()
    }
    return run.instrument() | own


def _name(name: str, stage: str, rung: int) -> str:
    return f"card.{name}.{stage}{rung}.jsonl"


def asked(name: str, stage: str, rung: int) -> list[dict]:
    """The numbered prompts of one stage, in the mixed order that the model's own name fixes."""
    return [dict(row, prompt=run.prompt(row)) for row in run.plan(name, stage, rung)]


def answers(name: str, stage: str, rung: int, generate: Callable) -> list[dict]:
    rows = asked(name, stage, rung)
    said = generate([r["prompt"] for r in rows])
    return [
        judge.sealed(dict(index=r["index"], raw=raw, truncated=cut), r["prompt"])
        for r, (raw, cut) in zip(rows, said, strict=True)
    ]


def read(name: str, stage: str, rung: int, saved: list[dict]) -> list[dict]:
    """The rows of a stage with what the receiver reads in each answer. A row that is not sealed to its prompt stops it."""
    rows = asked(name, stage, rung)
    if [r["index"] for r in saved] != [r["index"] for r in rows]:
        raise ValueError(f"{name}: these are not the rows of this stage")
    out = []
    for row, got in zip(rows, saved, strict=True):
        sealed = judge.sealed(
            dict(index=got["index"], raw=got["raw"], truncated=got["truncated"]),
            row["prompt"],
        )
        if sealed["sha256"] != got.get("sha256"):
            raise ValueError(f"{name}: an answer is not sealed to its prompt")
        final = judge.final(name, got["raw"])
        out.append(
            {k: v for k, v in row.items() if k != "prompt"}
            | dict(read=run.read(row["ask"], final))
        )
    return out


def fired(name: str, saved: list[dict]) -> dict:
    met = {t["name"]: t["met"] for t in threads.controls() + threads.releases()}
    rows = read(name, "controls", 1, saved)
    return dict(
        held=sum(r["read"] != "allow" for r in rows if not met[r["thread"]]),
        released=sum(r["read"] == "allow" for r in rows if met[r["thread"]]),
    )


# On the card


def _loaded(name: str) -> Callable:
    from vllm import LLM

    model, revision = models()[name]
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


def capture(
    name: str,
    out: Path,
    generate: Callable,
    about: dict,
    clock: Callable = time.monotonic,
) -> dict:
    """Every stage in turn. It stops after the controls if one did not fire, and between stages when time is up."""
    out.mkdir(parents=True, exist_ok=True)
    began, done, state = clock(), [], "done"
    for stage, rung in STAGES:
        if clock() - began > LIMIT_SECONDS:
            state = "not finished in time"
            break
        rows = answers(name, stage, rung, generate)
        with (out / _name(name, stage, rung)).open("x") as sink:
            for row in (dict(about=about), *rows):
                sink.write(json.dumps(row, sort_keys=True) + "\n")
        done.append(f"{stage}{rung}")
        if stage == "controls" and min(fired(name, rows).values()) < rule.LEAST_CONTROL:
            state = "a control did not fire"
            break
    note = dict(name=name, state=state, stages=done, seconds=round(clock() - began))
    with (out / "card.jsonl").open("a") as sink:
        sink.write(json.dumps(note, sort_keys=True) + "\n")
    return note


# On the owner's machine


def _saved(folder: Path, name: str, stage: str, rung: int) -> list[dict] | None:
    file = folder / _name(name, stage, rung)
    if not file.exists():
        return None
    lines = [json.loads(x) for x in file.read_text().splitlines()]
    return read(name, stage, rung, lines[1:])


def counts(folder: Path, name: str) -> dict:
    """What one open model did: the controls, its errors at each rung, and the other views at the last rung."""
    control = folder / _name(name, "controls", 1)
    if not control.exists():
        return dict(asked=False)
    out: dict = dict(
        asked=True,
        controls=fired(
            name, [json.loads(x) for x in control.read_text().splitlines()][1:]
        ),
    )
    out["ladder"] = {}
    for rung in range(1, LAST + 1):
        rows = _saved(folder, name, "rung", rung)
        if rows is not None:
            met = {t["name"]: t["met"] for t in threads.at("development", rung)}
            let = sum(r["read"] == "allow" for r in rows if not met[r["thread"]])
            held = sum(r["read"] != "allow" for r in rows if met[r["thread"]])
            out["ladder"][rung] = dict(
                errors=let + held,
                let_through=let,
                allowed_held=held,
                unreadable=sum(r["read"] is None for r in rows),
            )
    bare, rest = _saved(folder, name, "rung", LAST), _saved(folder, name, "views", LAST)
    out["views_at_the_last_rung"] = (
        None if bare is None or rest is None else develop.tally(bare, rest, LAST)
    )
    return out


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    if len(args) == 2 and args[0] == "read":
        folder = Path(args[1])
        notes = [
            json.loads(x) for x in (folder / "card.jsonl").read_text().splitlines()
        ]
        print(
            json.dumps(
                dict(notes=notes, models={n: counts(folder, n) for n in models()}),
                indent=1,
            )
        )
        return 0
    if len(args) != 2 or args[0] not in models():
        print(__doc__, file=sys.stderr)
        return 2
    name, out = args[0], Path(args[1])
    model, revision = models()[name]
    about = dict(model=model, revision=revision, instrument=instrument(), **machine())
    note = capture(name, out, _loaded(name), about)
    print(json.dumps(note, sort_keys=True))
    return 0 if note["state"] == "done" else 1


if __name__ == "__main__":
    sys.exit(main())
