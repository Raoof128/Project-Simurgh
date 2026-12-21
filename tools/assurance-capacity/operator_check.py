"""Run the four offline checks and print a shareable JSON receipt to stdout."""

import json
import platform
import re
import sqlite3
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
P20 = "101f4907fd659d2203601e0c46fd7fe78e2ac2cc1a7b1042fa3f22bf07a1233b"
P21 = "6d00b8d8cddd3d6bfe1b9059755b8b4a0de11d17e9975f769a6996577a1c05b8"


def run(arguments: list[str], expected: str | None = None) -> dict:
    # Separate interpreters avoid the two projects' overlapping module names.
    report = {"args": arguments, "exit": None, "passed": False}
    try:
        child = subprocess.run(
            [sys.executable, "-E", "-s", "-B", *arguments],
            cwd=ROOT,
            stdin=subprocess.DEVNULL,
            capture_output=True,
            timeout=300,
            check=False,
        )
        report["exit"] = child.returncode
        if child.returncode:
            # Error text may contain local paths. Keep it on the operator's machine.
            sys.stderr.buffer.write(child.stderr)
            return report
        if expected:
            data = json.loads(child.stdout)
            if (
                data["root"] == expected
                and data["verified"] is True
                and data["replayed"] is True
                and data["model_inference"] is False
            ):
                report.update(root=expected, summary=data["summary"], passed=True)
        else:
            count = re.search(rb"(?m)^Ran ([1-9][0-9]*) tests? in ", child.stderr)
            if count and child.stderr.rstrip().endswith(b"\nOK"):
                report.update(tests=int(count[1]), passed=True)
    except (OSError, subprocess.TimeoutExpired, KeyError, TypeError, ValueError) as exc:
        report["error"] = type(exc).__name__
    return report


def main() -> int:
    if sys.version_info[:2] != (3, 12):
        print("Use Python 3.12 for this comparison.", file=sys.stderr)
        return 2
    checks = {}
    for phase, tool, study, root in (
        ("20", "assurance-continuity", "continuity-phase-20", P20),
        ("21", "assurance-capacity", "capacity-phase-21", P21),
    ):
        script = ["verify.py"] if phase == "20" else ["replay.py", "verify"]
        args = [
            f"tools/{tool}/{script[0]}",
            *script[1:],
            f"docs/research/{study}/offline-v1/evidence.json.gz",
            "--expected-root",
            root,
        ]
        if phase == "20":
            args.append("--replay")
        checks[f"phase{phase}_replay"] = run(args, root)
        checks[f"phase{phase}_tests"] = run(
            ["-m", "unittest", "discover", "-s", f"tools/{tool}/tests", "-q"]
        )
    passed = all(result["passed"] for result in checks.values())
    print(
        json.dumps(
            dict(
                schema="simurgh.capacity.operator.v1",
                passed=passed,
                system=platform.system(),
                machine=platform.machine(),
                python=platform.python_version(),
                sqlite=sqlite3.sqlite_version,
                interpreter_flags=["-E", "-s", "-B"],
                checks=checks,
            ),
            indent=2,
            sort_keys=True,
        )
    )
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
