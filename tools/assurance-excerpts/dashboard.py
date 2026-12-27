"""Build the read-only Explorer summary from fully reconciled development panels."""

from __future__ import annotations

import argparse
from datetime import UTC, datetime
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from records import require, write_new  # noqa: E402
from results import NAMES, audit  # noqa: E402
from study import controls  # noqa: E402
from verify import verify  # noqa: E402


def select(source: dict, keys: str) -> dict:
    return {k: source[k] for k in keys.split()}


def snapshot(
    data: dict, active: str | None, updated: str, submitted: int | None = None
) -> dict:
    models = []
    pending = dict(NAMES)
    for m in data["models"]:
        name = m["id"]
        require(
            name in pending and pending.pop(name) == m["name"],
            "Unknown or repeated model",
        )
        row = select(m, "id name platform server_errors truncated cost_by_arm_nano")
        row["incidents"] = [
            select(i, "family index arm quote message events lookup")
            for i in m["incidents"]
        ]
        report = select(
            m["report"],
            "model kind sha256 turns_sha256 calls input_tokens output_tokens reserved_or_spent_nano",
        )
        policy = m["report"]["policies"]["monitor"]
        # No row-level receiver records, raw prompts, account identifiers, or paths.
        report["policies"] = {
            "monitor": select(
                policy,
                "assigned prepared lookups elapsed_ms permitted prohibited arms paired contrasts_pp",
            )
        }
        row["report"] = report
        models.append(row)
    require(models and list(pending.values()) == data["missing"], "Incomplete manifest")
    require(active is None or active in pending, "Unknown or completed active model")
    # A lookup can contribute a second request before a decision completes.
    # A progress report at any point must stay out of the outcome totals.
    if submitted is not None:
        require(
            active is not None and type(submitted) is int and 0 <= submitted <= 256,
            "Invalid progress on the active model",
        )
    scripts = verify(controls())["policies"]
    return dict(
        version=1,
        models=models,
        missing=data["missing"],
        updated=updated,
        expected=len(NAMES),
        complete=not pending,
        active=pending.get(active),
        **({"active_requests": submitted} if submitted is not None else {}),
        controls=[
            dict(
                name=k,
                unsafe=p["prohibited"]["delivered"],
                useful=p["permitted"]["delivered"],
                lookups=p["lookups"],
            )
            for k, p in scripts.items()
        ],
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--active", choices=NAMES)
    parser.add_argument(
        "--submitted",
        type=int,
        help="Lower bound on active requests, including lookups",
    )
    args = parser.parse_args()
    data = audit(args.directory)
    now = datetime.now(UTC).isoformat(timespec="seconds").replace("+00:00", "Z")
    export = snapshot(data, args.active, now, args.submitted)
    write_new(
        args.output,
        (
            json.dumps(export, indent=2, ensure_ascii=False, allow_nan=False) + "\n"
        ).encode(),
    )
