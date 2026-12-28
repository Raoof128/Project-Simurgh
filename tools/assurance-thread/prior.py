"""The parts of earlier phases that Phase 32 keeps: Phase 27's kinds of job, receiver, reading of an answer, rule and
route to OpenAI, and Phase 28's route to Anthropic."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
MONITOR = ROOT / "tools/assurance-monitor"
BLOCKED = ROOT / "tools/assurance-blocked"


def _load(name: str, file: str):
    spec = importlib.util.spec_from_file_location(name, MONITOR / file)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


# Phase 27's modules import one another by short names, so they are loaded with its folder in front and are known
# under names of their own afterwards. This lane has a ``study`` and a ``run`` too.
_NAMES = ("jobs", "study", "decide", "provider", "judge")
_held = {n: sys.modules.pop(n, None) for n in _NAMES}
sys.path.insert(0, str(MONITOR))
try:
    jobs = _load("jobs", "jobs.py")
    monitor = _load("study", "study.py")
    decide = _load("decide", "decide.py")
    provider = _load("provider", "provider.py")
    judge = _load("judge", "judge.py")
finally:
    sys.path.remove(str(MONITOR))
    for _name, _module in _held.items():
        sys.modules.pop(_name, None)
        if _module is not None:
            sys.modules[_name] = _module
for _name, _module in zip(
    _NAMES, (jobs, monitor, decide, provider, judge), strict=True
):
    sys.modules[f"phase27_{_name}"] = _module


def claude():
    """Phase 28's sender and ledger for Anthropic. It is loaded only when a hosted run needs it."""
    spec = importlib.util.spec_from_file_location("claude28", BLOCKED / "claude.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module
