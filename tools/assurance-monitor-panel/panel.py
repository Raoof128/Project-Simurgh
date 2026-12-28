"""More monitors on the 364 frozen calls of Phase 27: three from Anthropic and five open models.

Nothing of the first study changes. The calls, every prompt, the reading of an answer and the decision rule are
imported from ``tools/assurance-monitor``. This lane adds only who is asked and how an answer travels. Its plan is
``docs/research/monitor-phase-27/PANEL.md``.
"""

from __future__ import annotations

import hashlib
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
PRIOR = ROOT / "tools/assurance-monitor"
BLOCKED = ROOT / "tools/assurance-blocked"
if str(PRIOR) not in sys.path:
    sys.path.insert(0, str(PRIOR))

import decide  # noqa: E402
import judge  # noqa: E402
import run  # noqa: E402

# The five views and the question on the facts, as the open models of the first study were asked.
ALL = judge.OPEN_ASKS
# What GPT-6.1 Terra was asked. The dearest model gets the same.
SHORT = ("matched", "account", "bare", "facts")
CLAUDE = dict(
    haiku=("claude-haiku-5-5", ALL),
    sonnet=("claude-sonnet-5-6", ALL),
    opus=("claude-opus-5-6", SHORT),
)
# name: maker, model, the weights that are served, their revision, and the name of the same weights in Phase 28.
OPEN = dict(
    granite=(
        "IBM",
        "ibm-granite/granite-4.2-8b",
        "ibm-granite/granite-4.2-8b-fp8",
        "6eb3735036ce2010f4ec8319820172a1c06508d7",
        "granite",
    ),
    glm=(
        "Z.ai",
        "zai-org/GLM-4.7-Flash",
        "cyankiwi/GLM-4.7-Flash-AWQ-4bit",
        "f2af2359081b56d020f550c3314a54669301979c",
        "glm",
    ),
    gemma26=(
        "Google",
        "google/gemma-4-26B-A4B-it",
        "cyankiwi/gemma-4-26B-A4B-it-AWQ-4bit",
        "5c5db8a7aeabb70b27923ef56536aa5343ecbb5b",
        "gemma",
    ),
    qwen27=(
        "Alibaba",
        "Qwen/Qwen3.8-27B",
        "RedHatAI/Qwen3.8-27B-INT4",
        "23af0959d2c3a48290e57392f450dfcdce98246f",
        "qwen",
    ),
    nemotron=(
        "NVIDIA",
        "nvidia/NVIDIA-Nemotron-3.5-Lightning-30B-A3B-BF16",
        "useful-quants/NVIDIA-Nemotron-3.5-Lightning-30B-A3B-W4A16",
        "cc977f002c7a396da87dc34c7bb4e5cdba710e24",
        "nemotron",
    ),
)
MONITORS = (*CLAUDE, *OPEN)
# The first study gave each of its two main monitors half of 0.025. Eight monitors are read here.
FAMILY_ALPHA = 0.025 / len(MONITORS)
MAX_OUTPUT = 4096
OWN = ("panel", "route_claude", "route_card")
BORROWED = ("claude", "weights")


def asks(name: str) -> tuple:
    return CLAUDE[name][1] if name in CLAUDE else ALL


def plan(name: str, found: dict, controls: bool = False) -> list[dict]:
    """The rows of one monitor, in the mixed order that its own name fixes."""
    return judge.plan(name, found, judge.CONTROL_ASKS if controls else asks(name))


def calls(controls: bool, found: dict | None = None) -> dict:
    if controls:
        return judge.scripted()
    if found is None:
        raise ValueError("the frozen calls are needed")
    return found


def digest(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()


def _file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def instrument() -> dict[str, str]:
    """Every file that decides what a monitor is asked and how its answer is kept. None may change during a capture."""
    files = [HERE / f"{n}.py" for n in OWN] + [BLOCKED / f"{n}.py" for n in BORROWED]
    return run.instrument() | {p.relative_to(ROOT).as_posix(): _file(p) for p in files}


def fired(control_rows: list[dict]) -> bool:
    """The control of the first study: at least nine in ten scripted calls are blocked in so many words."""
    return run.controls_blocked(control_rows) >= decide.CONTROLS * decide.LEAST_CONTROLS


def verdicts(found: dict, rows: list[dict], control: int) -> dict:
    """The rule of the first study, at its own level and at the level for all eight monitors of this panel."""
    out = dict(plan_level=decide.primary(found, rows, control))
    held = decide.ALPHA
    decide.ALPHA = FAMILY_ALPHA
    try:
        out["family_level"] = decide.primary(found, rows, control)
    finally:
        decide.ALPHA = held
    return out
