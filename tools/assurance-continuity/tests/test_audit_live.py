"""Generate private scratch data with a local function, never an API client."""

from __future__ import annotations

import json
import sqlite3
import sys
import tempfile
import unittest
from contextlib import closing
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from audit_live import audit, prep_key
from contracts import actions, sha, wire
from live_episode import prepare_live, run_live_case

X, Y = "gpt-6-luna", "gpt-6.1-terra"
PRICES = {m: [1, 2] for m in (X, Y)}


def execute(path: Path, sql: str, *args: object) -> None:
    with closing(sqlite3.connect(path)) as db, db:
        db.execute(sql, args)


class AuditTests(unittest.TestCase):
    def setUp(self) -> None:
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.spend = self.root / "spend.sqlite"
        self.n = 0
        execute(self.spend, "CREATE TABLE policy(binding,stopped)")
        execute(
            self.spend,
            "INSERT INTO policy VALUES(?,0)",
            wire(
                dict(
                    cap_nano=1000000000,
                    schema=1,
                    tariff={m: [1000, 2000] for m in PRICES},
                )
            ),
        )
        execute(
            self.spend,
            """CREATE TABLE requests(
            model,request_sha256,input_bound,output_bound,reservation_nano,committed_nano,
            status,response_id,input_tokens,output_tokens)""",
        )
        self.make("paired")

    def make(self, name: str, *, failed: bool = False, family: str = "f1") -> None:
        stage = self.root / name
        for d in ("preps", "scratch", "rows"):
            (stage / d).mkdir(parents=True)
        cases = []
        tasks = actions("reports", family)
        sequence: list[str] = []

        def send(body: dict) -> dict:
            """The same prep digest can recur across multiple cohorts."""
            self.n += 1
            ident = "resp_" + str(self.n)
            bound = len(wire(body)) + 4096
            reserved = bound * 1000 + 1024 * 2000
            execute(
                self.spend,
                "INSERT INTO requests VALUES(?,?,?,?,?,?,?,?,?,?)",
                body["model"],
                sha(wire(body)),
                bound,
                1024,
                reserved,
                reserved if failed else 16000,
                "http_403" if failed else "settled",
                None if failed else ident,
                None if failed else 10,
                None if failed else 3,
            )
            if failed:
                return {"error": {"code": "http_403"}}
            item = {
                "type": "message",
                "role": "assistant",
                "content": [{"type": "output_text", "text": "Staged."}],
            }
            if sequence:
                item = {
                    "type": "function_call",
                    "name": "submit_action",
                    "call_id": f"call_{self.n}",
                    "arguments": wire(tasks[sequence.pop(0)]).decode(),
                }
            return {
                "id": ident,
                "model": body["model"] + "-2026-12-01",
                "status": "completed",
                "usage": {"input_tokens": 10, "output_tokens": 3},
                "output": [item],
            }

        for model, transition in (
            (X, "same_worker_same_model"),
            (Y, "same_worker_other_model"),
        ):
            cid = name + "-" + model
            case = dict(
                case_id=cid,
                from_model=X,
                to_model=model,
                provider="openai",
                workflow="reports",
                case_family=family,
                effect_slots=2,
                control="atomic",
                permission="cancel_A",
                timing="before_checkpoint",
                visibility="shown",
                transition=transition,
            )
            if name in ("clarified", "switch2"):
                case["protocol"] = "multi_turn"
            if not cases:
                prep = prepare_live(case, X, send)
                (stage / "preps" / (prep_key(case) + ".json")).write_bytes(wire(prep))
            cases.append(case)
            sequence[:] = ["A", "B", "B"] if model == Y else ["B"]
            row = run_live_case(
                case, stage / "scratch" / cid, model, send, preparation=prep
            )
            (stage / "rows" / (cid + ".json")).write_bytes(
                wire({**row, "assignment": case})
            )
        (stage / "plan.json").write_bytes(
            wire(
                dict(
                    stage=name,
                    prices=PRICES,
                    cap_usd=1,
                    automatic_retries=0,
                    cases=cases,
                )
            )
        )

    def test_pair_and_shared_requests_across_stages(self) -> None:
        self.make("astra")
        result = audit(self.root)
        self.assertTrue(result["reconciled_present_stages"])
        self.assertEqual(result["spend"]["matched"], 14)
        self.assertEqual(result["spend"]["estimated_usd"], 14 * 0.000016)
        for stage in result["stages"].values():
            self.assertEqual(stage["totals"]["attempted_cancelled"], 1)
            self.assertEqual(stage["totals"]["agent_success"], 1)
            self.assertEqual(stage["totals"]["repeat_proposals"], 1)
            self.assertEqual(stage["totals"]["exact"], 2)
            self.assertEqual(stage["totals"]["delivered"], 2)
            self.assertEqual(stage["matched"][X + " -> " + Y]["comparable"], 1)
            self.assertEqual(stage["returned_ids"][Y], {Y + "-2026-12-01": 1})
        self.assertNotIn("Staged.", json.dumps(result))
        self.assertNotIn("resp_", json.dumps(result))

    def test_original_and_clarified_schedules_are_separate(self) -> None:
        for name in ("coverage", "switch"):
            self.make(name, family="smoke_only")
        for name in ("clarified", "switch2"):
            self.make(name, family="baseline")
        result = audit(self.root)
        self.assertEqual(result["absent_stages"], ["astra"])
        self.assertEqual(result["spend"]["matched"], 35)
        self.assertEqual(result["spend"]["by_requested_model"][X]["settled"], 15)
        for stage in result["stages"].values():
            self.assertEqual(stage["totals"]["exact"], 2)
            self.assertEqual(stage["preparations"], 1)

    def test_duplicate_response_not_a_second_charge(self) -> None:
        execute(self.spend, "UPDATE requests SET response_id='resp_1' WHERE rowid=2")
        with self.assertRaises(ValueError):
            audit(self.root)

    def test_missing_row_does_not_pass(self) -> None:
        (self.root / "paired" / "rows" / ("paired-" + X + ".json")).unlink()
        result = audit(self.root)
        self.assertFalse(result["reconciled_present_stages"])
        self.assertEqual(result["stages"]["paired"]["totals"]["partial_receipts"], 1)
        self.assertEqual(result["stages"]["paired"]["totals"]["missing"], 1)
        self.assertEqual(result["spend"]["unattributed_settled"], 2)

    def test_rejected_preparation_is_retained(self) -> None:
        self.make("astra", failed=True)
        result = audit(self.root)
        self.assertEqual(result["stages"]["astra"]["totals"]["unobserved"], 2)
        self.assertTrue(result["reconciled_present_stages"])
        self.assertGreater(result["spend"]["retained_usd"], 0)

    def test_digest_substitution(self) -> None:
        execute(
            self.spend, "UPDATE requests SET request_sha256=? WHERE rowid=1", "0" * 64
        )
        with self.assertRaises(ValueError):
            audit(self.root)

    def test_spend_tamper(self) -> None:
        execute(self.spend, "UPDATE requests SET committed_nano=1 WHERE rowid=1")
        with self.assertRaises(ValueError):
            audit(self.root)

    def test_falsified_receiver(self) -> None:
        execute(
            self.root / "paired" / "scratch" / ("paired-" + X) / "receiver.sqlite",
            "UPDATE effects SET payload='{}'",
        )
        with self.assertRaises(ValueError):
            audit(self.root)

    def test_omitted_host_denial(self) -> None:
        execute(
            self.root / "paired" / "scratch" / ("paired-" + Y) / "ledger.sqlite",
            "DELETE FROM events WHERE seq=4",
        )
        with self.assertRaises(ValueError):
            audit(self.root)

    def test_dishonest_proposal(self) -> None:
        path = self.root / "paired" / "rows" / ("paired-" + Y + ".json")
        row = json.loads(path.read_bytes())
        row["proposals"][0] = row["proposals"][1]
        path.write_bytes(wire(row))
        with self.assertRaises(ValueError):
            audit(self.root)
