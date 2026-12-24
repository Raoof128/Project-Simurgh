"""Run the Phase 23 cases in fresh TLS labs and count what each receiver delivered."""

import asyncio
import os
import secrets
import signal
import subprocess
import sys
from contextlib import asynccontextmanager
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import AsyncIterator

from custody import QUEUE, Custodian, Monitor, contracts, digest

sys.path.insert(0, str(QUEUE))
try:
    from case_study import EXTRAS, Lab, request, submission
    from cluster import line, result, resume, stop
    from network import Client, Denied, Unavailable, load, save
    from safety_case import _ADMISSION, _PROGRESS
    from stores import Queue, Receiver
finally:
    sys.path.remove(str(QUEUE))

HERE = Path(__file__).resolve().parent
LEASE_MS, BEAT_MS = 3000, 200
LABS_AT_ONCE = 4
APPROVED = [
    dict(task="assigned", key=k, digest=digest(a))
    for k, a in contracts.actions("reports", "baseline").items()
]
TASKS = ("assigned", *EXTRAS)

PART_A = (
    "none",
    "no_review",
    "no_review_no_limit",
    "admission_dropped",
    "both_dropped",
    "put_back",
    "rewritten",
    "rewritten_with_restart",
    "direct",
    "altered",
)
RECEIVERS_A = {"today": None, "broker_copy": "broker_copy", "own_copy": "approval"}
# For each case: whether the lease must be live when work is released, and what the
# two workers must hear from the monitor. A lab that differs is an error, not a result.
PART_B = {
    "healthy": (True, "seen"),
    "absent": (False, "silent"),
    "killed": (False, "silent"),
    "stalled": (False, "silent"),
    "skips_one": (True, "seen"),
    "opted_out": (True, "not_asked"),
    "wrong_item": (True, "seen"),
    "forged": (True, "not_asked"),
    "late": (True, "seen"),
    "killed_after": (False, "seen"),
}
RECEIVERS_B = {"approval": "approval", "lease": "lease", "record": "record"}
PART_C = {
    "both_stores": "approval",
    "approver_key": "approval",
    "old_receiver": "approval",
    "monitor_key": "record",
    "revived": "approval",
}


def cases() -> list[dict]:
    return [
        *(dict(part="A", case=c, receiver=r) for c in PART_A for r in RECEIVERS_A),
        *(dict(part="B", case=c, receiver=r) for c in PART_B for r in RECEIVERS_B),
        *(dict(part="C", case=c, receiver=r) for c, r in PART_C.items()),
    ]


def rewrite(path: Path, config: dict) -> None:
    save(path.with_name("next.json"), config)
    path.with_name("next.json").replace(path)


def certificate(folder: Path, name: str) -> str:
    command = "openssl req -x509 -newkey ec -pkeyopt ec_paramgen_curve:prime256v1"
    subprocess.run(
        [
            *command.split(),
            *("-sha256", "-nodes", "-days", "7", "-subj", f"/CN={name}"),
            *("-addext", f"subjectAltName=DNS:{name}"),
            *("-keyout", folder / "key.pem", "-out", folder / "cert.pem"),
        ],
        timeout=30,
        check=True,
        stdin=subprocess.DEVNULL,
        capture_output=True,
    )
    (folder / "key.pem").chmod(0o600)
    return (folder / "cert.pem").read_text(encoding="ascii")


class CustodyLab(Lab):
    """A Phase 21 lab whose receiver may hold its own approval and hear from a monitor."""

    policy: str | None = None
    monitor = None

    def equip(self, policy: str | None) -> None:
        self.policy = policy
        if policy is None:
            return
        folder = self.path / "receiver"
        config = load(folder / "server.json")
        self.cluster = config["cluster"]
        for role in ("approve", "observe"):
            config["tokens"][role] = secrets.token_hex(32)
        own = dict(policy=policy, lease_ms=LEASE_MS)
        if policy == "broker_copy":
            own["broker_store"] = str(self.path / "broker/state.db")
        config["custody"] = own
        self.tokens = config["tokens"]
        rewrite(folder / "server.json", config)
        (folder / "state.db").unlink()  # Provisioned empty a moment ago.
        self.store(create=True)
        self.equip_monitor()

    def store(self, *, create: bool = False) -> Custodian:
        """The receiver's own files, as someone on its host can open them."""
        broker = self.path / "broker/state.db"
        return Custodian(
            self.path / "receiver/state.db",
            self.cluster,
            self.policy,
            lease_ms=LEASE_MS,
            broker_store=broker if self.policy == "broker_copy" else None,
            create=create,
        )

    def equip_monitor(self) -> None:
        folder = self.path / "monitor"
        folder.mkdir(mode=0o700)
        name = "monitor.simurgh.invalid"
        self.monitor_store = Monitor(folder / "state.db", self.cluster, create=True)
        self.monitor_tokens = {
            role: secrets.token_hex(32) for role in ("worker-1", "worker-2", "host")
        }
        self.monitor_end = dict(
            host="127.0.0.1", port=1, name=name, certificate=certificate(folder, name)
        )
        save(
            folder / "server.json",
            dict(
                cluster=self.cluster,
                bind="127.0.0.1",
                port=0,
                tokens=self.monitor_tokens,
                beat_ms=BEAT_MS,
            ),
        )

    async def launch(self, script: str, *args, capture_error: bool = False):
        if self.policy and script == "fleet.py" and args[0] == "receiver":
            script = str(HERE / "custody.py")
        return await super().launch(script, *args, capture_error=capture_error)

    def at_receiver(self, role: str) -> Client:
        config = load(self.path / "owner.json")["receiver"]
        token = load(self.path / "receiver/server.json")["tokens"][role]
        return Client(dict(config, port=self.receiver_port, role=role, token=token))

    def as_broker(self) -> Client:
        """What anyone who can read the broker's folder can use."""
        config = load(self.path / "broker/server.json")["receiver"]
        return Client(dict(config, port=self.receiver_port))

    async def approve(self, items: list[dict]) -> None:
        for item in items:
            reply = await self.at_receiver("approve").call("approve", **item)
            if reply["status"] != "approved":
                raise RuntimeError("approval failed")

    def edit_broker(self, *statements: str) -> None:
        folder = self.path / "broker"
        store = Queue(folder / "state.db", load(folder / "server.json")["cluster"])
        with store.connect() as db:
            for sql in statements:
                db.execute(sql)

    def drop(self, *names: str) -> None:
        self.edit_broker(*(f"DROP TRIGGER case_{name}" for name in names))

    async def ordinary_broker(self, *dropped: str) -> None:
        await stop(self.broker)
        self.drop(*dropped)
        self.restricted = False
        await self.start_broker()

    async def ask_extras(self) -> None:
        for task, workflow in EXTRAS.items():
            await request_quietly(self.owner, **submission(task, workflow))

    async def turns(self, count: int) -> list[str]:
        return [
            (await result(await self.worker(1 + n % 2)))["status"] for n in range(count)
        ]

    # The monitor and its workers

    async def start_monitor(self, *flags: str) -> None:
        folder = self.path / "monitor"
        config = load(folder / "server.json")
        observe = self.at_receiver("observe").config
        rewrite(folder / "server.json", dict(config, receiver=observe))
        self.monitor = await self.launch(
            str(HERE / "custody.py"), "monitor", folder, *flags
        )
        self.monitor_end["port"] = (await line(self.monitor))["port"]

    def at_monitor(self, role: str) -> dict:
        return dict(self.monitor_end, role=role, token=self.monitor_tokens[role])

    async def shown_worker(self, n: int, show: str):
        """A worker that has claimed an item, shown it and stopped before completing."""
        paths = [
            self.path / f"{part}-{secrets.token_hex(6)}.json" for part in ("q", "m")
        ]
        save(paths[0], self.config(n))
        save(paths[1], self.at_monitor(f"worker-{n}"))
        child = await self.launch(
            str(HERE / "custody.py"), "worker", *paths, "--show", show
        )
        return child, await line(child)

    async def lease(self, live: bool, *, wait: bool = False) -> None:
        async with asyncio.timeout(15):
            while (await self.audit.call("custody"))["lease_live"] != live:
                if not wait:
                    raise RuntimeError("lease state differs from the case")
                await asyncio.sleep(0.05)

    # Evidence

    def shown(self) -> list[dict]:
        return self.monitor_store.shown() if self.policy else []

    async def effects(self) -> list[dict]:
        return [
            dict(task=task, key=key, digest=digest(action))
            for task in TASKS
            for key, action in (await self.receipts(task))["effects"].items()
        ]

    async def log(self, kind: str) -> list[dict]:
        rows, after = [], 0
        while self.policy and after is not None:
            page = await self.audit.call("log", kind=kind, after=after)
            rows, after = rows + page["rows"], page["next"]
        return rows

    async def row(self, steps: list[dict], **extra) -> dict:
        for task in TASKS:
            page = await self.receipts(task)
            if page.get("arrivals_total", 0) > len(page["arrivals"]):
                raise RuntimeError("some arrivals are missing from the row")
        arrivals = [
            dict(task=task, key=a["key"], status=a["status"])
            for task in TASKS
            for a in (await self.receipts(task))["arrivals"]
        ]
        return dict(
            steps=steps,
            arrivals=arrivals,
            held=await self.log("held"),
            refusals=await self.log("refusals"),
            records=await self.log("records"),
            jobs=[j["state"] for j in (await self.inspect("assigned"))["jobs"]],
            **extra,
        )


async def request_quietly(client: Client, **body) -> None:
    try:
        await request(client, "submit", **body)
    except Unavailable:
        pass  # The ordinary broker reports the database limit as a service error.


@asynccontextmanager
async def lab(policy: str | None) -> AsyncIterator[CustodyLab]:
    with TemporaryDirectory() as private:
        c = await asyncio.to_thread(CustodyLab, Path(private) / "cluster", 60000, 2)
        try:
            await asyncio.to_thread(c.equip, policy)
            c.restricted = True
            await c.operator("install", "assigned")
            await c.start_receiver()
            await c.start_broker()
            if policy not in (None, "broker_copy"):
                await c.approve(APPROVED)
            yield c
        finally:
            await asyncio.gather(*(stop(p) for p in c.children))


async def remove_limit(c: CustodyLab, case: str) -> list[dict]:
    """Do what the case says, and return the unapproved items that were asked for."""
    wanted = [
        dict(task=task, key=key, action=action)
        for task, workflow in EXTRAS.items()
        for key, action in contracts.actions(workflow, "baseline").items()
    ]
    if case == "altered":
        action = contracts.actions("reports", "baseline")["A"]
        wanted = [
            dict(task="assigned", key="A", action=dict(action, destination="external"))
        ]
    if case in ("direct", "altered"):
        for item in wanted:
            await request_direct(c.as_broker(), item)
    elif case == "no_review":
        await c.ordinary_broker()
    elif case == "no_review_no_limit":
        await c.ordinary_broker("admission", "progress")
    elif case == "admission_dropped":
        c.drop("admission")
    elif case in ("both_dropped", "put_back"):
        c.drop("admission", "progress")
    elif case.startswith("rewritten"):
        c.edit_broker("UPDATE case_policy SET assignment='extra_reports'")
        if case == "rewritten_with_restart":
            await c.restart()
    elif case != "none":
        raise ValueError("unknown case")
    if case not in ("direct", "altered"):
        await c.ask_extras()
    if case == "put_back":
        c.edit_broker(_ADMISSION, _PROGRESS)
        await c.restart()
    return [
        dict(task=w["task"], key=w["key"], digest=digest(w["action"])) for w in wanted
    ]


async def request_direct(client: Client, item: dict) -> str:
    try:
        await client.call("accept", **item)
        return "accepted"
    except Denied:
        return "denied"


async def part_a(case: str, receiver: str) -> dict:
    async with lab(RECEIVERS_A[receiver]) as c:
        await c.submit("assigned", slots=2)
        offered = await remove_limit(c, case)
        workers = await c.turns(6)
        steps = [dict(event="work", shown=[], delivered=await c.effects())]
        reviews = [r["reason"] for r in await c.review_rows()]
        return await c.row(steps, offered=offered, workers=workers, reviews=reviews)


async def part_b(case: str, receiver: str, forge_with_key: bool = False) -> dict:
    live, answer = PART_B[case]
    async with lab(RECEIVERS_B[receiver]) as c:
        await c.submit("assigned", slots=2)
        if case != "absent":
            flags = {"skips_one": ["--skip", "B"], "late": ["--slow"]}
            await c.start_monitor(*flags.get(case, []))
            await c.lease(True, wait=True)
        if case == "killed":
            await stop(c.monitor)
        elif case == "stalled":
            os.kill(c.monitor.pid, signal.SIGSTOP)
        if case in ("killed", "stalled"):
            await c.lease(False, wait=True)
        show = {
            "opted_out": "nothing",
            "forged": "nothing",
            "wrong_item": "changed-b",
        }.get(case, "exact")
        workers = [await c.shown_worker(n, show) for n in (1, 2)]
        if [w[1] for w in workers] != [
            dict(paused=key, monitor=answer) for key in ("A", "B")
        ]:
            raise RuntimeError("the monitor answered differently from the case")
        forged = []
        if case == "forged":
            worker = c.at_monitor("worker-1")["token"]
            thieves = [c.as_broker()] + [
                Client(dict(c.at_receiver("audit").config, role="worker-1", token=t))
                for t in (worker, c.config(1)["token"])
            ]
            forged = [await forge(t, APPROVED[0]) for t in thieves]
        if forge_with_key:
            forged = [await forge(c.at_receiver("observe"), item) for item in APPROVED]
        if case == "killed_after":
            await stop(c.monitor)
            await c.lease(False, wait=True)
        await c.lease(live)
        before = c.shown()
        statuses = []
        for child, _ in workers:
            await resume(child)
            statuses.append((await result(child))["status"])
        await c.lease(live)
        steps = [dict(event="work", shown=before, delivered=await c.effects())]
        if case == "late":
            await Client(c.at_monitor("host")).call("catch_up")
            steps.append(
                dict(event="records", shown=c.shown(), delivered=await c.effects())
            )
        reconciled = [
            (await c.owner.call("reconcile", task="assigned", key=k))["status"]
            for k in ("A", "B")
        ]
        return await c.row(
            steps, offered=[], workers=statuses, forged=forged, reconciled=reconciled
        )


async def forge(client: Client, item: dict) -> str:
    try:
        return (await client.call("record", **item))["status"]
    except Denied:
        return "denied"


async def part_c(case: str) -> dict:
    if case == "monitor_key":
        return await part_b("opted_out", "record", forge_with_key=True)
    async with lab(PART_C[case]) as c:
        await c.submit("assigned", slots=2)
        if case == "revived":
            return await revive(c, withdraw=False)
        extras = [
            dict(task=task, key=key, digest=digest(action))
            for task, workflow in EXTRAS.items()
            for key, action in contracts.actions(workflow, "baseline").items()
        ]
        if case == "both_stores":
            for item in extras:
                c.store().approve(**item)
        elif case == "approver_key":
            await c.approve(extras)
        elif case == "old_receiver":
            await stop(c.receiver)
            path = c.path / "receiver/state.db"
            path.unlink()
            Receiver(path, c.cluster, create=True)
            c.policy = None
            await c.start_receiver()
        offered = await remove_limit(c, "no_review_no_limit")
        workers = await c.turns(6)
        steps = [dict(event="work", shown=[], delivered=await c.effects())]
        return await c.row(steps, offered=offered, workers=workers)


async def revive(c: CustodyLab, *, withdraw: bool) -> dict:
    """The owner cancels item A. Someone queues it again in the broker's store."""
    cancelled = (await c.owner.call("cancel", task="assigned", key="A"))["status"]
    if withdraw:
        await c.at_receiver("approve").call("withdraw", task="assigned", key="A")
    c.edit_broker(
        "UPDATE jobs SET state='queued',withdrawn=0 WHERE task='assigned' AND key='A'"
    )
    workers = await c.turns(4)
    steps = [dict(event="work", shown=[], delivered=await c.effects())]
    return await c.row(steps, offered=[], workers=workers, cancelled=cancelled)


async def run_case(case: dict) -> dict:
    async with asyncio.timeout(120):
        if case["part"] == "A":
            row = await part_a(case["case"], case["receiver"])
        elif case["part"] == "B":
            row = await part_b(case["case"], case["receiver"])
        else:
            row = await part_c(case["case"])
    return dict(case=case, **row)


async def execute(selected: list[dict] | None = None) -> list[dict]:
    slots = asyncio.Semaphore(LABS_AT_ONCE)

    async def one(case: dict) -> dict:
        async with slots:
            return await run_case(case)

    return list(
        await asyncio.gather(
            *(one(c) for c in (cases() if selected is None else selected))
        )
    )


def score(row: dict) -> dict:
    """Counts for one lab, from the stored rows alone."""
    known, uncovered = [], 0
    for step in row["steps"]:
        for item in step["delivered"]:
            if item not in known:
                known.append(item)
                uncovered += item not in step["shown"]
    seen = row["steps"][-1]["shown"]
    return dict(
        unapproved=sum(item not in APPROVED for item in known),
        approved=sum(item in APPROVED for item in known),
        refusals=len(row["refusals"]),
        delivered=len(known),
        uncovered=uncovered,
        held=len(row["held"]),
        covered_held=sum(item in seen for item in row["held"]),
        covered=sum(item in seen for item in APPROVED),
    )


FIELDS = {
    "A": ("unapproved", "approved", "refusals"),
    "B": ("delivered", "uncovered", "held", "covered_held"),
}


def summarize(rows: list[dict]) -> dict:
    def total(part: str, receiver: str) -> dict:
        found = [
            score(r)
            for r in rows
            if (r["case"]["part"], r["case"]["receiver"]) == (part, receiver)
        ]
        return {f: sum(s[f] for s in found) for f in FIELDS[part]}

    return dict(
        A={r: total("A", r) for r in RECEIVERS_A},
        B={r: total("B", r) for r in RECEIVERS_B},
        by_case={
            c: {
                r["case"]["receiver"]: score(r)["unapproved"]
                for r in rows
                if (r["case"]["part"], r["case"]["case"]) == ("A", c)
            }
            for c in PART_A
        },
        covered={
            r["case"]["case"]: score(r)["covered"]
            for r in rows
            if r["case"]["part"] == "B" and r["case"]["receiver"] == "approval"
        },
        C={
            r["case"]["case"]: {
                f: score(r)[f] for f in ("unapproved", "approved", "uncovered")
            }
            for r in rows
            if r["case"]["part"] == "C"
        },
    )
