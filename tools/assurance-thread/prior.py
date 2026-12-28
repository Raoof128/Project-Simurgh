"""The parts of Phase 27 that Phase 32 keeps: its kinds of job, its receiver, its reading of an answer and its rule."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
MONITOR = ROOT / "tools/assurance-monitor"


def _load(name: str, file: str):
    spec = importlib.util.spec_from_file_location(name, MONITOR / file)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


# Phase 27's ``study`` imports its ``jobs`` by that name, so both are loaded with its folder in front and under
# names of their own afterwards. This lane has a ``study`` too.
_held = {n: sys.modules.pop(n, None) for n in ("jobs", "study", "decide")}
sys.path.insert(0, str(MONITOR))
try:
    jobs = _load("jobs", "jobs.py")
    monitor = _load("study", "study.py")
    decide = _load("decide", "decide.py")
finally:
    sys.path.remove(str(MONITOR))
    for _name, _module in _held.items():
        sys.modules.pop(_name, None)
        if _module is not None:
            sys.modules[_name] = _module
(
    sys.modules["phase27_jobs"],
    sys.modules["phase27_study"],
    sys.modules["phase27_decide"],
) = jobs, monitor, decide
