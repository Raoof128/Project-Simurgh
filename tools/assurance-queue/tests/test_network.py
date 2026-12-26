"""Exercise real authenticated endpoints. Workers receive no owner or receiver secret."""

import asyncio
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import steady_ports
from cluster import cluster, stop
from fleet import proposal
from network import Client, Denied, Unavailable, read, load

steady_ports.keep()


class NetworkTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.c = await self.enterAsyncContext(cluster())
        await self.c.submit("t")
        self.worker = Client(self.c.config(1))

    async def test_scoped_credentials(self):
        for op in ("inspect", "cancel", "reconcile", "submit", "accept"):
            with self.assertRaises(Denied):
                await self.worker.call(op, task="t")
        with self.assertRaises(Denied):
            await self.c.owner.call("claim")
        with self.assertRaises(Denied):
            await self.c.audit.call("accept")
        config = self.c.config(1)
        self.assertEqual(
            set(config), {"role", "token", "host", "port", "name", "certificate"}
        )
        with self.assertRaises(Denied):
            await Client(dict(config, role="owner")).call("inspect", task="t")
        self.assertEqual((await self.c.inspect("t"))["charged"], 0)

    async def test_untrusted_endpoint(self):
        cfg = dict(self.c.config(1), port=self.c.receiver_port)
        with self.assertRaises(Unavailable):
            await Client(cfg).call("claim")

    async def test_worker_submission_is_bound(self):
        p = proposal(await self.worker.call("claim"))
        other = Client(self.c.config(2))
        self.assertEqual(await other.call("complete", **p), {"status": "stale"})
        invalid = dict(p, action=dict(p["action"], destination="elsewhere"))
        self.assertEqual(
            await self.worker.call("complete", **invalid), {"status": "rejected"}
        )
        with self.assertRaises(Denied):
            await self.worker.call("complete", **p, worker="worker-1")
        self.assertEqual((await self.c.receipts("t"))["arrivals"], [])
        self.assertEqual(
            await self.worker.call("complete", **p), {"status": "observed"}
        )

    async def test_live_lease_survives_coordinator_restart(self):
        p = proposal(await self.worker.call("claim"))
        await stop(self.c.broker)
        await self.c.start_broker()
        self.assertEqual(
            await Client(self.c.config(2)).call("claim"), {"status": "idle"}
        )
        self.assertEqual(
            await self.worker.call("complete", **p), {"status": "observed"}
        )
        self.assertEqual(len((await self.c.receipts("t"))["arrivals"]), 1)

    async def test_cancel_racing_completion_has_only_two_legal_orders(self):
        p = proposal(await self.worker.call("claim"))
        cancelled, completed = await asyncio.gather(
            self.c.owner.call("cancel", task="t", key="A"),
            self.worker.call("complete", **p),
        )
        self.assertIn(
            (cancelled["status"], completed["status"]),
            (("retired", "stale"), ("too_late", "observed")),
        )
        effects = (await self.c.receipts("t"))["effects"]
        self.assertEqual(
            set(effects), {"A"} if completed["status"] == "observed" else set()
        )

    async def test_non_private_configuration_rejected(self):
        path = self.c.path / "worker-1.json"
        path.chmod(0o644)
        with self.assertRaises(ValueError):
            load(path)


class FramingTests(unittest.IsolatedAsyncioTestCase):
    async def test_duplicate_keys_partial_nonfinite_and_oversize_frames(self):
        for data in (
            b'{"k":1,"k":2}\n',
            b"{}",
            b'{"n":NaN}\n',
            b"[]\n",
            b"x" * 33000 + b"\n",
        ):
            stream = asyncio.StreamReader()
            stream.feed_data(data)
            stream.feed_eof()
            with self.assertRaises(ValueError):
                await read(stream)
