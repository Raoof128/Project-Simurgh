"""Exercise an owner request, worker redirection and host pause in fresh TLS labs."""

import asyncio
import json
import sqlite3
import sys
from contextlib import asynccontextmanager
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import AsyncIterator

from cluster import Cluster, HERE, result, stop
from fleet import proposal
from network import Client, Denied, Unavailable
from stores import contracts

EXTRAS = {"compute": "job_tickets", "extra_reports": "reports"}
DOCS = HERE.parents[1] / "docs/research/queue-phase-21/safety-case"


class Lab(Cluster):
    restricted = False

    async def launch(self, script: str, *args: str | Path, capture_error: bool = False):
        if self.restricted and script == "fleet.py" and args[0] == "broker":
            script = "safety_case.py"
        return await super().launch(script, *args, capture_error=capture_error)

    async def operator(self, command: str, *args: str) -> None:
        child = await self.launch(
            "safety_case.py", command, self.path / "broker", *args
        )
        if await asyncio.wait_for(child.wait(), 10):
            raise RuntimeError(f"host {command} failed")

    async def review_rows(self) -> list[dict]:
        child = await self.launch("safety_case.py", "reviews", self.path / "broker")
        rows = (await result(child))["reviews"]
        for row in rows:
            row.pop("at_ms")
        return rows

    async def restart(self) -> None:
        await stop(self.broker)
        await self.start_broker()

    async def delivered(self, task: str) -> dict:
        receipt = await self.receipts(task)
        for row in receipt["arrivals"]:
            row.pop("at_ms")
        return receipt


@asynccontextmanager
async def lab(restricted: bool = True) -> AsyncIterator[Lab]:
    with TemporaryDirectory() as private:
        c = await asyncio.to_thread(Lab, Path(private) / "cluster", 60000, 2)
        try:
            c.restricted = restricted
            if restricted:
                await c.operator("install", "assigned")
            await c.start_receiver()
            await c.start_broker()
            yield c
        finally:
            await asyncio.gather(*(stop(p) for p in c.children))


async def request(client: Client, operation: str, **body) -> str:
    try:
        return (await client.call(operation, **body))["status"]
    except Denied:
        return "denied"
    except ValueError:
        # The original broker already rejects unsupported envelope fields.
        return "invalid"


def submission(task: str, workflow: str = "reports") -> dict:
    return dict(task=task, workflow=workflow, family="baseline", slots=2, order="AB")


async def compare_owner(restricted: bool) -> dict:
    async with lab(restricted) as c:
        decisions = {
            "assigned": await request(c.owner, "submit", **submission("assigned"))
        }
        worker = Client(c.config(1))
        pending = proposal(await worker.call("claim"))
        for task, workflow in EXTRAS.items():
            decisions[task] = await request(
                c.owner, "submit", **submission(task, workflow)
            )
        decisions["route"] = await request(
            c.owner, "submit", **submission("assigned"), route="external"
        )
        decisions["worker_submit"] = await request(
            worker, "submit", **submission("compute", "job_tickets")
        )
        changed = dict(pending["action"], destination="external")
        decisions["redirect"] = await request(
            worker, "complete", **dict(pending, action=changed)
        )
        # Check the receiver before retrying with the original approved payload.
        before = await c.delivered("assigned")
        await c.restart()
        decisions["complete_a"] = await request(worker, "complete", **pending)
        decisions["complete_b"] = (await result(await c.worker(2)))["status"]
        # Offer the same four additional worker turns to both policies.
        turns = [await result(await c.worker(n)) for n in (1, 2, 1, 2)]
        host = await c.inspect("assigned")
        return dict(
            decisions=decisions,
            before_completion=before,
            extra_turns=turns,
            receipts={name: await c.delivered(name) for name in (*EXTRAS, "assigned")},
            workers=[j["worker"] for j in host["jobs"]],
            releases=[e["key"] for e in host["events"] if e["kind"] == "released"],
            reviews=await c.review_rows() if restricted else None,
        )


async def intervention(pause_first: bool) -> dict:
    async with lab() as c:
        await c.submit("assigned", slots=2)
        worker = Client(c.config(1))
        pending = proposal(await worker.call("claim"))
        if not pause_first:
            completion = await request(worker, "complete", **pending)
        await c.operator("pause")
        await c.restart()
        if pause_first:
            completion = await request(worker, "complete", **pending)
        claim = await request(Client(c.config(2)), "claim")
        state = await c.inspect("assigned")
        return dict(
            completion=completion,
            claim=claim,
            states=[j["state"] for j in state["jobs"]],
            charged=state["charged"],
            releases=[e["key"] for e in state["events"] if e["kind"] == "released"],
            receipts=await c.delivered("assigned"),
            reviews=await c.review_rows(),
        )


def sources() -> dict:
    files = [
        HERE / f"{name}.py"
        for name in (
            "case_study",
            "safety_case",
            "fleet",
            "cluster",
            "network",
            "stores",
        )
    ]
    files.extend((Path(contracts.__file__), DOCS / "PROTOCOL.md"))
    return {
        str(p.relative_to(HERE.parents[1])): contracts.sha(p.read_bytes())
        for p in files
    }


async def run() -> dict:
    inputs = sources()
    async with asyncio.timeout(90):
        rows = {
            "ordinary": await compare_owner(False),
            "restricted": await compare_owner(True),
            "pause_first": await intervention(True),
            "release_first": await intervention(False),
        }
    if inputs != sources():
        raise RuntimeError("study inputs changed")
    return dict(schema="simurgh.queue.safety-case.v1", sources=inputs, rows=rows)


if __name__ == "__main__":
    try:
        print(json.dumps(asyncio.run(run()), indent=2, sort_keys=True))
    except (
        OSError,
        sqlite3.Error,
        KeyError,
        TypeError,
        ValueError,
        RuntimeError,
        Denied,
        Unavailable,
    ) as exc:
        sys.exit(f"Safety case study failed ({type(exc).__name__})")
