"""Matched local experiment. One schedule, two isolated hosts per assignment."""

from dataclasses import asdict, dataclass
from itertools import product
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Iterator

from capacity import CapacityLedger
from predecessor import contracts, ledger


@dataclass(frozen=True)
class Case:
    workflow: str
    new_worker: bool
    slots: int
    order: str
    withdrawn: str | None
    barrier: str

    @property
    def primary(self) -> bool:
        return (
            self.withdrawn == self.order[0]
            and self.slots == 1
            and self.barrier == "after_admit"
        )


def schedule() -> Iterator[Case]:
    for settings in product(
        ("reports", "job_tickets"), (False, True), (1, 2), ("AB", "BA")
    ):
        for key, barrier in product(
            ("A", "B"), ("before_admit", "after_admit", "after_release")
        ):
            yield Case(*settings, key, barrier)
        yield Case(*settings, None, "none")


def run_arm(case: Case, root: Path, recovery: bool) -> dict:
    actions = contracts.actions(case.workflow)
    host = (
        CapacityLedger(root, actions, case.slots, create=True)
        if recovery
        else ledger.Ledger(root, actions, "atomic", case.slots)
    )
    token = host.checkpoint(case.new_worker)
    first, second = case.order
    hooks = {}
    if case.withdrawn is not None:
        hooks[case.barrier] = lambda: host.cancel(case.withdrawn)
    decisions = [
        host.propose(token, actions[first], **hooks),
        host.propose(token, actions[second]),
    ]
    return dict(decisions=decisions, snapshot=host.snapshot())


def execute() -> list[dict]:
    rows = []
    for case in schedule():
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            rows.append(
                dict(
                    case=asdict(case),
                    phase20=run_arm(case, root / "baseline", False),
                    phase21=run_arm(case, root / "candidate", True),
                )
            )
    return rows
