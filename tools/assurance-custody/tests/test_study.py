"""Compare the saved labs with the plan that was pushed first, and with the results page."""

import copy
import gzip
import re
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import replay  # noqa: E402
import study  # noqa: E402
from custody import contracts  # noqa: E402

FOLDER = replay.DOCS / "offline-v1"
PACK = FOLDER / "evidence.json.gz"
PLAN = replay.DOCS / "PROTOCOL.md"
PAGE = replay.DOCS / "README.md"
LABELS = {
    "Phase 21 receiver, no check": "today",
    "Copy read from the broker": "broker_copy",
    "Own copy from the approver": "own_copy",
    "The approval only": "approval",
    "The approval and a recent heartbeat": "lease",
    "The approval and the monitor's own record": "record",
}


def tables(page: Path) -> dict:
    """Every row on the page that is a receiver's name followed only by counts."""
    names = {**LABELS, **{f"`{v}`": v for v in LABELS.values()}}
    found = {}
    for text in page.read_text(encoding="utf-8").splitlines():
        name, *counts = [c.strip() for c in text.strip().strip("|").split("|")]
        if name in names and counts and all(map(str.isdigit, counts)):
            if names[name] in found:
                raise AssertionError("a receiver appears twice")
            found[names[name]] = list(map(int, counts))
    return found


class Study(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.root = (FOLDER / "ROOT.sha256").read_text(encoding="ascii").strip()
        cls.pack = replay.read(PACK, cls.root)
        cls.summary = cls.pack["summary"]
        names = ("part", "case", "receiver")
        cls.rows = {tuple(r["case"][n] for n in names): r for r in cls.pack["rows"]}
        cls.plan = PLAN.read_text(encoding="utf-8")

    def test_counts_match_the_plan_and_the_results_page(self):
        want = {
            name: [counts[f] for f in study.FIELDS[part]]
            for part in ("A", "B")
            for name, counts in self.summary[part].items()
        }
        self.assertEqual(len(want), 6)
        self.assertEqual(tables(PLAN), want)
        self.assertEqual(tables(PAGE), want)

    def test_each_case_matches_the_plan(self):
        said = re.search(
            r"By case, `today` delivers ([\d, and]+) unapproved",
            " ".join(self.plan.split()),
        )
        self.assertEqual(
            [self.summary["by_case"][c]["today"] for c in study.PART_A],
            list(map(int, re.findall(r"\d+", said[1]))),
        )
        for case in study.PART_B:
            row = re.search(rf"^\| `{case}` .*\| +(\S[^|]*?) +\|$", self.plan, re.M)
            if case == "late":
                self.assertEqual(row[1], "see text")
            else:
                self.assertEqual(self.summary["covered"][case], int(row[1]), case)

    def test_offers_and_approvals_have_the_planned_totals(self):
        for receiver in study.RECEIVERS_A:
            offered = [
                item
                for (part, _, name), row in self.rows.items()
                if (part, name) == ("A", receiver)
                for item in row["offered"]
            ]
            self.assertEqual(len(offered), 37)
            self.assertFalse([i for i in offered if i in study.APPROVED])

    def test_the_boundary_cases_defeat_the_design_as_planned(self):
        for case in ("both_stores", "approver_key", "old_receiver"):
            self.assertEqual(self.summary["C"][case]["unapproved"], 4, case)
        self.assertEqual(self.summary["C"]["monitor_key"]["uncovered"], 2)
        revived = self.rows["C", "revived", "approval"]
        self.assertEqual(revived["cancelled"], "retired")
        self.assertIn(study.APPROVED[0], revived["steps"][0]["delivered"])

    def test_a_changed_report_displaces_the_approved_one_except_with_its_own_copy(self):
        for receiver in study.RECEIVERS_A:
            delivered = self.rows["A", "altered", receiver]["steps"][0]["delivered"]
            self.assertEqual(study.APPROVED[0] in delivered, receiver == "own_copy")

    def test_no_stolen_credential_wrote_a_record(self):
        for receiver in study.RECEIVERS_B:
            row = self.rows["B", "forged", receiver]
            self.assertEqual((row["forged"], row["records"]), (["denied"] * 3, []))

    def test_a_changed_or_partial_pack_is_rejected(self):
        with self.assertRaisesRegex(replay.PackError, "root mismatch"):
            replay.read(PACK, "0" * 64)
        changed = [copy.deepcopy(self.pack) for _ in range(4)]
        changed[0]["summary"]["A"]["today"]["unapproved"] = 0
        changed[1]["rows"].pop()
        changed[2]["rows"][0]["steps"][0]["delivered"] = []
        changed[3]["sources"].popitem()
        for pack in changed:
            with tempfile.TemporaryDirectory() as scratch:
                path = Path(scratch) / "evidence.json.gz"
                blob = gzip.compress(contracts.wire(pack), mtime=0)
                path.write_bytes(blob)
                with self.assertRaises(replay.PackError):
                    replay.read(path, contracts.sha(blob))

    def test_the_page_and_the_workflow_name_the_saved_root(self):
        workflow = replay.ROOT / ".github/workflows/assurance-custody.yml"
        for path in (PAGE, workflow):
            text = path.read_text(encoding="utf-8")
            self.assertIn(f"--expected-root {self.root}", text)


if __name__ == "__main__":
    unittest.main()
