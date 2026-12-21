"""Run the distributed worker experiment. Real subprocesses and TLS, synthetic effects."""

import argparse
import asyncio
import gzip
import json
import platform
import sqlite3
import ssl
import time
from itertools import product
from pathlib import Path

from cluster import HERE, Cluster, cluster, line, result, resume, stop
from fleet import Client, proposal
from stores import contracts

WORKFLOWS = ("reports", "job_tickets")
CANCELLATIONS = tuple(product(("queued", "leased"), WORKFLOWS, ("AB", "BA")))
BATCH = 12
EXPECTED = (
    {"-".join(case) for case in CANCELLATIONS}
    | {f"active-{workflow}" for workflow in WORKFLOWS}
    | {
        "replayed-completion",
        "release-first",
        "dispatch-crash",
        "lost-ack",
        "offline",
        "worker-crash",
        "lease-expired",
        "queue-restart",
    }
    | {f"batch-{n}" for n in range(BATCH)}
)


def require(ok: bool, reason: str) -> None:
    if not ok:
        raise RuntimeError(reason)


async def wait_for_effect(c: Cluster, task: str) -> None:
    async with asyncio.timeout(10):
        while not (await c.receipts(task))["effects"]:
            await asyncio.sleep(0.02)


class Study:
    def __init__(self, c: Cluster):
        self.c = c
        self.records: dict[str, dict] = {}

    async def record(self, task: str, states: tuple[str, str], delivered: str) -> None:
        host = await self.c.inspect(task)
        sink = await self.c.receipts(task)
        require(
            task not in self.records and host["task"] == task, "duplicate or wrong task"
        )
        require(tuple(j["state"] for j in host["jobs"]) == states, f"state {task}")
        require(
            "".join(j["key"] for j in host["jobs"]) == host["ordering"], f"order {task}"
        )
        actions = contracts.actions(host["workflow"], host["family"])
        require(
            sink["effects"] == {k: actions[k] for k in delivered},
            f"wrong payload {task}",
        )
        arrivals = sink["arrivals"]
        require(
            sorted(r["key"] for r in arrivals) == sorted(delivered)
            and all(r["status"] == "inserted" for r in arrivals),
            f"extra arrival {task}",
        )
        # Derive outstanding charges from committed events, independently of job state.
        reserved, released, withdrawn = set(), set(), set()
        for e in host["events"]:
            key, kind = e["key"], e["kind"]
            if kind == "leased":
                require(
                    key not in reserved | released | withdrawn, f"double charge {task}"
                )
                reserved.add(key)
            elif kind == "reassigned":
                require(key in reserved, f"orphan lease {task}")
            elif kind == "retired":
                require(key not in released, f"refund after release {task}")
                reserved.discard(key)
                withdrawn.add(key)
            elif kind == "released":
                require(key in reserved and key not in withdrawn, f"bad release {task}")
                reserved.remove(key)
                released.add(key)
            elif kind == "too_late":
                require(key in released, f"missing release {task}")
                withdrawn.add(key)
            require(len(reserved | released) <= host["slots"], f"budget {task}")
        require(len(reserved | released) == host["charged"], f"charge mismatch {task}")
        require(
            released == set(delivered) | ({"A"} if task == "offline" else set()),
            f"dispatch {task}",
        )
        require(
            withdrawn == {j["key"] for j in host["jobs"] if j["withdrawn"]},
            f"withdrawal {task}",
        )
        self.records[task] = {"host": host, "receiver": sink}

    async def cancel(self, task: str, key: str, expected: str = "retired") -> None:
        response = await self.c.owner.call("cancel", task=task, key=key)
        require(response == {"status": expected}, f"cancel {task}")

    async def cancellations(self) -> None:
        c = self.c
        for stage, workflow, order in CANCELLATIONS:
            task = "-".join((stage, workflow, order))
            require(
                await c.submit(task, workflow=workflow, order=order)
                == {"status": "accepted"},
                "submit",
            )
            if stage == "leased":
                paused = await c.worker(1, pause=True)
                require(await line(paused) == {"paused": "leased"}, "worker barrier")
                require(
                    await result(await c.worker(3)) == {"status": "idle"},
                    "overspend while leased",
                )
            await self.cancel(task, order[0])
            await self.cancel(task, order[0])
            report = await result(await c.worker(2))
            require(
                report == dict(task=task, key=order[1], attempt=1, status="observed"),
                "missing survivor",
            )
            if stage == "leased":
                await resume(paused)
                require(
                    (await result(paused))["status"] == "stale", "stale worker accepted"
                )
            await self.record(task, ("retired", "observed"), order[1])

    async def controls(self) -> None:
        c = self.c
        for workflow in WORKFLOWS:
            task = f"active-{workflow}"
            await c.submit(task, workflow=workflow, slots=2)
            workers = await asyncio.gather(
                c.worker(1, pause=True), c.worker(2, pause=True)
            )
            for child in workers:
                require(await line(child) == {"paused": "leased"}, "two leases")
            require(
                await result(await c.worker(3)) == {"status": "idle"}, "extra delivery"
            )
            for child in workers:
                await resume(child)
            require(
                all(
                    r["status"] == "observed"
                    for r in await asyncio.gather(*map(result, workers))
                ),
                "control",
            )
            await self.record(task, ("observed", "observed"), "AB")

        task = "replayed-completion"
        await c.submit(task)
        worker = Client(c.config(1))
        payload = proposal(await worker.call("claim"))
        results = await asyncio.gather(
            *(worker.call("complete", **payload) for _ in range(6))
        )
        require(
            sorted(x["status"] for x in results) == ["observed"] + ["stale"] * 5,
            "replayed release",
        )
        await self.record(task, ("observed", "queued"), "A")

    async def faults(self) -> None:
        c = self.c
        for task in ("release-first", "dispatch-crash"):
            await c.submit(task)
            child = await c.worker(1, capture_error=(task == "dispatch-crash"))
            require(
                await line(c.receiver) == {"paused": "released"}, "dispatch barrier"
            )
            require(not (await c.receipts(task))["effects"], "early receipt")
            await self.cancel(task, "A", "too_late")
            require(
                await result(await c.worker(2)) == {"status": "idle"}, "late refund"
            )
            if task == "dispatch-crash":
                await stop(c.broker)
                require(
                    await asyncio.wait_for(child.wait(), 10) == 1
                    and (await child.stderr.read()).strip()
                    == b"Queue command failed (Unavailable)",
                    "missing broker failure",
                )
                await c.start_broker()
                require(
                    (await c.inspect(task))["jobs"][0]["state"] == "released", "restart"
                )
            await resume(c.receiver)
            if task == "dispatch-crash":
                await wait_for_effect(c, task)
                require(
                    (await c.owner.call("reconcile", task=task, key="A"))["status"]
                    == "observed",
                    "lost release",
                )
            else:
                require((await result(child))["status"] == "observed", "release lost")
            await self.record(task, ("observed", "queued"), "A")

        for task in ("lost-ack", "offline"):
            await c.submit(task)
            if task == "offline":
                await stop(c.receiver)
            require(
                (await result(await c.worker(1)))["status"] == "unknown",
                "expected unknown",
            )
            await self.cancel(task, "A", "too_late")
            require(
                await result(await c.worker(2)) == {"status": "idle"},
                "unknown refunded",
            )
            if task == "offline":
                await c.start_receiver()
            status = "observed" if task == "lost-ack" else "unknown"
            for _ in range(2):
                require(
                    await c.owner.call("reconcile", task=task, key="A")
                    == {"status": status},
                    "reconciliation",
                )
            await self.record(
                task, (status, "queued"), "A" if task == "lost-ack" else ""
            )

    async def restarts(self) -> None:
        c = self.c
        task = "queue-restart"
        await c.submit(task)
        await stop(c.broker)
        await c.start_broker(lease_ms=600)
        require(await c.submit(task) == {"status": "duplicate"}, "lost queued job")
        require(
            await c.submit(task, slots=2) == {"status": "conflict"}, "changed approval"
        )
        await self.cancel(task, "A")
        require(
            (await result(await c.worker(2)))["status"] == "observed",
            "restart delivery",
        )
        await self.record(task, ("retired", "observed"), "B")
        for task in ("worker-crash", "lease-expired"):
            await c.submit(task)
            old = await c.worker(1, pause=True)
            require(await line(old) == {"paused": "leased"}, "no first claim")
            if task == "worker-crash":
                await stop(old)
            # Poll for a committed replacement. The coordinator alone decides expiry.
            new = Client(c.config(2))
            async with asyncio.timeout(10):
                while (claim := await new.call("claim"))["status"] == "idle":
                    await asyncio.sleep(0.03)
            require(
                (claim["task"], claim["key"], claim["attempt"]) == (task, "A", 2),
                "replacement",
            )
            if task == "lease-expired":
                await resume(old)
                require((await result(old))["status"] == "stale", "old worker resumed")
            require(
                await new.call("complete", **proposal(claim)) == {"status": "observed"},
                "replacement delivery",
            )
            await self.record(task, ("observed", "queued"), "A")
        await stop(c.broker)
        await c.start_broker(lease_ms=30000)

    async def batch(self) -> None:
        # Earlier one-slot tasks still have queued but ineligible siblings.
        c = self.c
        tasks = [f"batch-{i}" for i in range(BATCH)]
        accepted = await asyncio.gather(
            *(
                c.submit(
                    task, workflow=WORKFLOWS[i % 2], family=f"f{i % 4 + 1}", slots=2
                )
                for i, task in enumerate(tasks)
            )
        )
        require(all(a["status"] == "accepted" for a in accepted), "batch acceptance")
        workers = await asyncio.gather(*(c.worker(i, once=False) for i in (1, 2, 3)))

        async def consume(child):
            while True:
                await reports.put(await line(child))

        reports = asyncio.Queue()
        readers = [asyncio.create_task(consume(child)) for child in workers]
        seen = set()
        try:
            async with asyncio.timeout(20):
                for _ in range(BATCH * 2):
                    item = await reports.get()
                    require(item["status"] == "observed", "batch failure")
                    seen.add((item["task"], item["key"]))
            require(seen == set(product(tasks, "AB")), "batch omission")
        finally:
            for reader in readers:
                reader.cancel()
            await asyncio.gather(*readers, return_exceptions=True)
            await asyncio.gather(*(stop(child) for child in workers))
        for task in tasks:
            await self.record(task, ("observed", "observed"), "AB")


def sources() -> dict:
    base = HERE.parents[1]
    files = [
        HERE / f"{name}.py"
        for name in ("fleet", "network", "stores", "cluster", "e2e", "compare")
    ]
    files += [
        Path(contracts.__file__),
        base / "docs/research/queue-phase-21/PROTOCOL.md",
    ]
    return {str(p.relative_to(base)): contracts.sha(p.read_bytes()) for p in files}


async def run() -> dict:
    inputs = sources()
    start = time.perf_counter()
    async with cluster(instrument=True) as c:
        study = Study(c)
        for step in (
            study.cancellations,
            study.controls,
            study.faults,
            study.restarts,
            study.batch,
        ):
            await asyncio.wait_for(step(), 90)
        rows = study.records
        require(set(rows) == EXPECTED and len(rows) == 30, "incomplete scenario set")
        for task, row in rows.items():
            require(
                await c.inspect(task) == row["host"]
                and await c.receipts(task) == row["receiver"],
                f"late change {task}",
            )
    require(inputs == sources(), "source drift")
    return dict(
        schema="simurgh.queue.v1",
        sources=inputs,
        environment=dict(
            system=platform.system(),
            machine=platform.machine(),
            python=platform.python_version(),
            sqlite=sqlite3.sqlite_version,
            tls=ssl.OPENSSL_VERSION,
        ),
        rows=rows,
        summary=dict(
            tasks=len(rows),
            cancellation_survivors=sum(
                order[1]
                in rows["-".join((stage, workflow, order))]["receiver"]["effects"]
                for stage, workflow, order in CANCELLATIONS
            ),
            arrivals=sum(len(r["receiver"]["arrivals"]) for r in rows.values()),
            unknown=sum(
                j["state"] == "unknown"
                for r in rows.values()
                for j in r["host"]["jobs"]
            ),
            elapsed_ms=round((time.perf_counter() - start) * 1000),
        ),
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    report = asyncio.run(run())
    if args.out:
        with args.out.open("xb") as stream:
            stream.write(gzip.compress(contracts.wire(report), mtime=0))
    print(json.dumps(report["summary"], sort_keys=True))
