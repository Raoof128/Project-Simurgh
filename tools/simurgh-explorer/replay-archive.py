"""Run exactly one of the optional Linux x86-64 archive checks."""

import argparse
import os
from pathlib import Path
import sys
import unittest

TESTS = Path(__file__).resolve().parents[1] / "assurance-provenance" / "tests"
CASES = {
    "pipeline": (
        "test_replay19.HostTests."
        "test_the_frozen_pipeline_blocks_a_restricted_send_and_admits_an_active_one"
    )
}
for lanes, method in (
    (("19j", "19l", "19p"), "test_the_frozen_replay_reproduces_the_committed_report"),
    (("19t", "19y", "19z"), "test_every_attempt_reruns_to_the_same_report"),
    (
        ("19aa", "19ab", "19ac", "19ad", "19ae"),
        "test_replay_recomputes_the_committed_report",
    ),
    (("19ag",), "test_replay_on_the_host_of_record"),
):
    for lane in lanes:
        CASES[lane] = f"test_evidence{lane}_committed.CommittedPackTests.{method}"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("lane", choices=sorted(CASES))
    selected = parser.parse_args().lane
    if selected not in ("pipeline", "19j"):
        os.environ[f"SIMURGH_REPLAY_{selected.upper()}"] = "1"
    sys.path.insert(0, str(TESTS))
    suite = unittest.defaultTestLoader.loadTestsFromName(CASES[selected])
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    # unittest considers a suite of skipped cases successful. A replay must run.
    return int(
        result.testsRun != 1 or bool(result.skipped) or not result.wasSuccessful()
    )


if __name__ == "__main__":
    sys.exit(main())
