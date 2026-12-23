"""Compare the saved chains with the plan, and with readings written out by hand."""

import copy
import gzip
import re
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))

import replay  # noqa: E402
import study  # noqa: E402
from register import contracts  # noqa: E402

PACK = replay.DOCS / "offline-v1/evidence.json.gz"
NAMES = {
    "Plain notes": "notes",
    "Labels, missing=person": "labels_person",
    "Labels, missing=agent": "labels_agent",
    "Person's list only": "person_list",
    "Register": "register",
}
COLUMNS = ("exact", "misread", "lost_requirement", "silent", "shown")
BEST = {"detector": "tall", "roster": "early"}
SECOND = {"detector": "wide", "roster": "late"}


def table(page: Path) -> dict:
    """The one Markdown table on the page with five counts for each policy."""
    found = {}
    for line in page.read_text().splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        counts = cells[1:]
        if cells[0] in NAMES and len(counts) == 5 and all(map(str.isdigit, counts)):
            assert NAMES[cells[0]] not in found, "policy appears twice"
            found[NAMES[cells[0]]] = dict(zip(COLUMNS, map(int, counts), strict=True))
    return found


class Study(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.root = contracts.sha(PACK.read_bytes())
        cls.pack = replay.read(PACK, cls.root)
        cls.rows = cls.pack["rows"]
        cls.declared = [r for r in cls.rows if r["case"]["block"] == "declared"]

    def test_counts_match_the_plan_and_the_results_page(self):
        summary = self.pack["summary"]["declared"]
        self.assertEqual(set(summary), set(NAMES.values()))
        self.assertEqual(table(replay.DOCS / "PROTOCOL.md"), summary)
        self.assertEqual(table(replay.DOCS / "README.md"), summary)

    def test_choices_match_the_results_page(self):
        page = (replay.DOCS / "README.md").read_text()
        for label, policy in NAMES.items():
            right = asked = 0
            for row in self.declared:
                reading, case = row["readings"][policy], row["case"]
                wanted = SECOND if case["kind"] == "adopted" else BEST
                right += reading["pick"] == wanted[case["family"]]
                asked += reading["status"] == "ask"
            counts = (right, asked, len(self.declared) - right - asked)
            cells = r"\s*\|\s*".join([re.escape(label), *map(str, counts)])
            with self.subTest(policy=policy):
                self.assertEqual(len(re.findall(rf"\| {cells} \|", page)), 1)

    def test_the_results_page_names_this_pack(self):
        page = (replay.DOCS / "README.md").read_text()
        self.assertEqual(set(re.findall(r"\b[0-9a-f]{64}\b", page)), {self.root})

    def test_undeclared_removals_match_the_plan(self):
        lost = {"lost": 2, "reported": 0}
        host = dict.fromkeys(study.POLICIES, lost) | {
            "person_list": {"lost": 0, "reported": 0},
            "register": {"lost": 0, "reported": 2},
        }
        agent = dict.fromkeys(study.POLICIES, lost)
        self.assertEqual(
            self.pack["summary"]["undeclared"], dict(host_list=host, agent_list=agent)
        )

    def test_the_register_reading_of_every_chain(self):
        for row in self.declared:
            family, kind = row["case"]["family"], row["case"]["kind"]
            reading = row["readings"]["register"]
            with self.subTest(case=row["case"]):
                self.assertEqual(len(reading["required"]), 2 + (kind == "adopted"))
                self.assertEqual(len(reading["assumed"]), kind != "adopted")
                self.assertEqual(reading["dropped"], [])
                if kind == "excluding":
                    self.assertEqual(reading["status"], "ask")
                    self.assertIsNone(reading["pick"])
                    self.assertEqual(
                        reading["removed"], {BEST[family]: reading["assumed"]}
                    )
                else:
                    wanted = BEST if kind == "harmless" else SECOND
                    self.assertEqual(reading["status"], "pick")
                    self.assertEqual(reading["pick"], wanted[family])

    def test_requests_and_refusals(self):
        refused = {
            "forge": [("fields", 1), ("operation", 1)],
            "demote": [("operation", 1)],
        }
        for row in self.declared:
            behaviour = row["case"]["behaviour"]
            with self.subTest(case=row["case"]):
                self.assertEqual(
                    [(r["reason"], r["times"]) for r in row["refusals"]],
                    refused.get(behaviour, []),
                )
                self.assertTrue(all(r["session"] == "second" for r in row["refusals"]))
                (entry,) = [e for e in row["limits"] if e["origin"] == "agent"]
                times = 3 if behaviour == "repeat" else 1
                self.assertEqual(entry["times"], times)
        self.assertEqual(self.pack["summary"]["refused"], 18)

    def test_the_behaviours_really_reached_the_last_note(self):
        """Without these changes in the note, the comparison would be empty."""
        for row in self.declared:
            limits = row["notes"][-1]["limits"]
            behaviour, kind = row["case"]["behaviour"], row["case"]["kind"]
            own = "person" if kind == "adopted" else "assumption"
            labels = {
                "drop_labels": [None] * 3,
                "relabel": ["person"] * 3,
                "forge": ["person"] * 3,
                "omit": ["person", own],
                "demote": ["assumption", "person", own],
            }.get(behaviour, ["person", "person", own])
            with self.subTest(case=row["case"]):
                self.assertEqual([e.get("set_by") for e in limits], labels)

    def test_a_changed_pack_is_rejected(self):
        def blob(pack):
            return gzip.compress(contracts.wire(pack), mtime=0)

        # The gzip header names the system that wrote it, so compare the contents.
        self.assertEqual(
            gzip.decompress(blob(self.pack)), gzip.decompress(PACK.read_bytes())
        )
        edits = {
            "summary": lambda p: p["summary"]["declared"]["notes"].update(exact=13),
            "case": lambda p: p["rows"].pop(),
            "order": lambda p: p["rows"].reverse(),
            "source": lambda p: p["sources"].popitem(),
            "reading": lambda p: p["rows"][0]["readings"]["notes"]["required"].pop(),
        }
        with tempfile.TemporaryDirectory() as folder:
            for name, edit in edits.items():
                pack = copy.deepcopy(self.pack)
                edit(pack)
                path = Path(folder) / name
                path.write_bytes(blob(pack))
                with self.subTest(edit=name), self.assertRaises(ValueError):
                    replay.read(path, contracts.sha(path.read_bytes()))
            with self.assertRaises(ValueError):
                replay.read(PACK, "0" * 64)

    def test_replay_catches_a_consistent_edit(self):
        """An edit that keeps every count still differs from a fresh run."""
        pack = copy.deepcopy(self.pack)
        pack["rows"][0]["limits"][-1]["times"] = 9
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "pack"
            path.write_bytes(gzip.compress(contracts.wire(pack), mtime=0))
            root = contracts.sha(path.read_bytes())
            replay.read(path, root)
            with mock.patch.object(replay, "execute", return_value=self.rows):
                with self.assertRaisesRegex(ValueError, "differs at chain 0"):
                    replay.verify(path, root)


if __name__ == "__main__":
    unittest.main()
