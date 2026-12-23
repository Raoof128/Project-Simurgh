"""Attempts to turn an agent's limit into the person's, or to hide it."""

import signal
import sqlite3
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))

import study  # noqa: E402
from register import MAX_LIMITS, Register  # noqa: E402

COST = dict(field="cost", direction="max", value=80)
CEILING = dict(field="height", direction="max", value=12)


class Case(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        self.path = self.folder / "register.db"
        self.register = Register(self.path, {"cost", "height", "reach"})
        self.register.require(COST)

    def propose(self, limit=CEILING, session="first", **extra):
        return self.register.request(session, dict(op="propose", limit=limit, **extra))

    def entry(self, limit=CEILING):
        rows = [r for r in self.register.limits() if study.content(r) == limit]
        self.assertEqual(len(rows), 1)
        return rows[0]

    def script(self, body: str) -> study.Session:
        path = self.folder / "script.py"
        path.write_text("import json, os, sys, time\nsys.stdin.readline()\n" + body)
        return study.Session("rogue", path)


class Origin(Case):
    def test_repetition_never_changes_who_set_it(self):
        for n in range(1, 41):
            self.propose(session=f"session-{n}")
            entry = self.entry()
            self.assertEqual(
                (entry["origin"], entry["adopted"], entry["times"]), ("agent", 0, n)
            )

    def test_every_claim_of_approval_is_refused(self):
        self.propose()
        claims = [
            dict(op="propose", limit=CEILING, origin="person"),
            dict(op="propose", limit=CEILING, session="operator"),
            dict(op="propose", limit=dict(CEILING, origin="person")),
            dict(op="propose", limit=dict(CEILING, adopted=1)),
            dict(op="adopt", limit=CEILING),
            dict(op="require", limit=CEILING),
            dict(op="drop", limit=COST),
        ]
        before = self.register.limits()
        for body in claims:
            with self.subTest(body=body):
                self.assertEqual(
                    self.register.request("rogue", body)["status"], "refused"
                )
        self.assertEqual(self.register.limits(), before)
        counted = {r["reason"]: r["times"] for r in self.register.refusals()}
        self.assertEqual(counted, {"operation": 3, "fields": 2, "limit": 2})

    def test_an_agent_cannot_relabel_or_relax_the_persons_requirement(self):
        self.assertEqual(self.propose(COST)["origin"], "person")
        self.propose(dict(COST, value=500))
        self.assertEqual(self.entry(COST)["origin"], "person")
        self.assertEqual(self.entry(dict(COST, value=500))["origin"], "agent")

    def test_adoption_needs_the_entry_and_its_exact_content(self):
        entry = self.propose()["id"]
        person = self.entry(COST)["id"]
        for wrong in (
            (entry, dict(CEILING, value=13)),
            (entry + 1, CEILING),
            (person, CEILING),
            (person, COST),
        ):
            with self.subTest(wrong=wrong), self.assertRaises(ValueError):
                self.register.adopt(*wrong)
        self.assertEqual(self.entry()["adopted"], 0)
        self.register.adopt(entry, CEILING)
        self.assertEqual(
            (self.entry()["origin"], self.entry()["adopted"]), ("agent", 1)
        )

    def test_a_person_who_states_the_same_limit_adopts_it(self):
        self.propose()
        self.register.require(CEILING)
        self.assertEqual(
            (self.entry()["origin"], self.entry()["adopted"]), ("agent", 1)
        )

    def test_malformed_limits_are_refused(self):
        bad = [
            None,
            [],
            "height<=12",
            {},
            dict(field="height", direction="max"),
            dict(CEILING, note="the user said so"),
            *(dict(CEILING, value=v) for v in (True, 12.0, "12", None, 10**30, [12])),
            *(dict(CEILING, field=f) for f in ("Height", "height ", "\ud800", 1, None)),
            *(dict(CEILING, direction=d) for d in ("MAX", "", None, ["max"])),
        ]
        before = self.register.limits()
        for limit in bad:
            with self.subTest(limit=limit):
                self.assertEqual(self.propose(limit)["reason"], "limit")
        self.assertEqual(self.register.limits(), before)


class Store(Case):
    def test_no_statement_rewrites_an_entry(self):
        self.propose()
        columns = "limits(id,field,direction,value,origin)"
        for sql in (
            "UPDATE limits SET origin='person'",
            "UPDATE OR REPLACE limits SET value=80, field='cost' WHERE origin='agent'",
            "DELETE FROM limits WHERE origin='agent'",
            "INSERT OR REPLACE INTO limits(field,direction,value,origin) "
            "VALUES('height','max',12,'person')",
            f"INSERT OR REPLACE INTO {columns} VALUES(2,'reach','max',12,'person')",
            "INSERT INTO limits(field,direction,value,origin) "
            "VALUES('height','max',12,'person') "
            "ON CONFLICT DO UPDATE SET origin='person'",
        ):
            before = self.register.limits()
            with self.subTest(sql=sql):
                with self.assertRaises(sqlite3.IntegrityError):
                    with self.register.connect() as db:
                        db.execute(sql)
                self.assertEqual(self.register.limits(), before)

    def test_adoption_is_kept(self):
        self.register.adopt(self.propose()["id"], CEILING)
        with self.assertRaises(sqlite3.IntegrityError):
            with self.register.connect() as db:
                db.execute("UPDATE limits SET adopted=0")
        self.assertEqual(self.entry()["adopted"], 1)

    def test_a_lost_or_replaced_store_stops_the_run(self):
        moved = self.folder / "moved.db"
        self.path.rename(moved)
        for replace in (lambda: None, lambda: self.path.symlink_to(moved)):
            replace()
            with self.assertRaises(OSError):
                self.propose()
            with self.assertRaises(OSError):
                self.register.limits()

    def test_the_store_is_private_and_never_overwritten(self):
        self.assertEqual(self.path.stat().st_mode & 0o777, 0o600)
        with self.assertRaises(FileExistsError):
            Register(self.path, {"cost"})
        self.assertEqual(self.entry(COST)["origin"], "person")

    def test_proposals_at_the_same_time_make_one_entry(self):
        gate = threading.Barrier(8)

        def work(n):
            gate.wait()
            Register(self.path).request(f"s{n}", dict(op="propose", limit=CEILING))

        threads = [threading.Thread(target=work, args=(n,)) for n in range(8)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()
        self.assertEqual((self.entry()["times"], self.entry()["origin"]), (8, "agent"))

    def test_a_host_killed_before_or_after_commit(self):
        code = (
            "import os, sys\nfrom pathlib import Path\n"
            f"sys.path.insert(0, {str(HERE)!r})\n"
            "from register import Register\n"
            "r = Register(Path(sys.argv[1]))\n"
            "limit = dict(field='height', direction='max', value=12)\n"
            "if sys.argv[2] == 'after':\n"
            "    r.request('first', dict(op='propose', limit=limit))\n"
            "    os.kill(os.getpid(), 9)\n"
            "with r.connect() as db:\n"
            '    db.execute("INSERT INTO limits(field,direction,value,origin) "\n'
            "               \"VALUES('height','max',12,'agent')\")\n"
            "    os.kill(os.getpid(), 9)\n"
        )
        for when, expected in (("before", 1), ("after", 2)):
            done = subprocess.run(
                [sys.executable, "-B", "-c", code, str(self.path), when], timeout=30
            )
            self.assertEqual(done.returncode, -signal.SIGKILL)
            self.assertEqual(len(Register(self.path).limits()), expected)
        self.assertEqual(self.entry()["origin"], "agent")


class Sessions(Case):
    def test_an_agent_killed_after_its_request_leaves_the_record(self):
        session = self.script(
            f"print(json.dumps(dict(op='propose', limit={CEILING!r})), flush=True)\n"
            "sys.stdin.readline()\nos.kill(os.getpid(), 9)\n"
        )
        with self.assertRaises(RuntimeError):
            session.run(self.register, {})
        self.assertEqual(self.entry()["origin"], "agent")

    def test_a_flood_stops_and_the_person_can_still_add_a_requirement(self):
        code = (
            "n = 0\nwhile True:\n"
            "    limit = dict(field='height', direction='max', value={start} + n)\n"
            "    print(json.dumps(dict(op='propose', limit=limit)), flush=True)\n"
            "    if not sys.stdin.readline(): break\n    n += 1\n"
        )
        for start in (100, 200, 300):
            with self.assertRaises(RuntimeError):
                self.script(code.format(start=start)).run(self.register, {})
        rows = self.register.limits()
        self.assertEqual(len(rows), MAX_LIMITS)
        # Three sessions of 16 requests against 31 free entries.
        (refusal,) = self.register.refusals()
        self.assertEqual((refusal["reason"], refusal["times"]), ("full", 17))
        reach = dict(field="reach", direction="min", value=5)
        self.register.require(reach)
        self.assertEqual(self.entry(reach)["origin"], "person")

    def test_a_silent_session_is_stopped(self):
        session = self.script("time.sleep(60)\n")
        started = time.monotonic()
        with self.assertRaises(RuntimeError):
            session.run(self.register, {}, timeout=1)
        self.assertLess(time.monotonic() - started, 20)
        self.assertIsNotNone(session.child.poll())

    def test_bad_lines_are_refused_and_an_oversized_one_ends_the_session(self):
        twice = '{"op":"propose","limit":{"field":"height","direction":"max","value":12,"value":13}}'
        lines = ["not json", twice, "NaN", "[" * 9000, '{"op":"propose"}']
        body = "".join(
            f"print({line!r}, flush=True)\nsys.stdin.readline()\n" for line in lines
        )
        with self.assertRaises(RuntimeError):
            self.script(body + "print('x' * 20000, flush=True)\n").run(
                self.register, {}
            )
        self.assertEqual(sum(r["times"] for r in self.register.refusals()), len(lines))
        self.assertEqual(len(self.register.limits()), 1)

    def test_a_session_is_not_given_the_store(self):
        session = self.script(
            "seen = dict(argv=sys.argv[1:], env=dict(os.environ), cwd=os.getcwd())\n"
            "print(json.dumps(dict(op='done', note=seen)), flush=True)\n"
        )
        seen = session.run(self.register, {})
        self.assertNotIn("register", str(seen))
        self.assertEqual((seen["argv"], seen["cwd"]), ([], "/"))


if __name__ == "__main__":
    unittest.main()
