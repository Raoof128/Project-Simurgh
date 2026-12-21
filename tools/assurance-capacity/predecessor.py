"""Read-only imports from the Phase 20 checkout. Run in a dedicated interpreter."""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
PRIOR = ROOT / "tools" / "assurance-continuity"
DOCS = ROOT / "docs" / "research" / "capacity-phase-21"

# Phase 20 uses top-level module names. Do not silently bind a different installation.
sys.path.insert(0, str(PRIOR))
try:
    import contracts
    import ledger
    import receivers
finally:
    sys.path.pop(0)

for module in (contracts, ledger, receivers):
    if Path(module.__file__).resolve() != PRIOR / f"{module.__name__}.py":
        raise ImportError("unexpected Phase 20 module")
