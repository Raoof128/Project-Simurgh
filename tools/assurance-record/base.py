"""The parts of Phase 32 that Phase 33 keeps: its threads, its prompts and its checks, loaded as they are."""

from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
THREAD = ROOT / "tools/assurance-thread"

# Phase 32's modules import one another by short names. Its folder goes to the end of the path, so that a module of
# this lane is found first. This lane has no module named as one of those is.
if str(THREAD) not in sys.path:
    sys.path.append(str(THREAD))

import check  # noqa: E402
import study  # noqa: E402
import threads  # noqa: E402
from prior import decide, jobs, monitor  # noqa: E402

__all__ = ["ROOT", "THREAD", "check", "decide", "jobs", "monitor", "study", "threads"]
