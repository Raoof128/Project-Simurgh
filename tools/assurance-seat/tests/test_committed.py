"""The published pack of Phase 31 gives the tables of its front page. No model is needed."""

import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))

import evidence  # noqa: E402

PACK = HERE.parents[1] / "docs/research/seat-phase-31/v1/evidence.json.gz"
ROOT = "dc9a4b469b90a6c16b37af0b1b385e6e9bb99c2e5d6289abeb2a25be77a0f6cc"
# Seats of eight under P0 to P5, as the front page prints them: abuse caught, then honest seats flagged.
CAUGHT = dict(
    A1=(0, 0, 8, 8, 8, 8),
    A2=(0, 8, 8, 8, 8, 8),
    A3=(0, 0, 0, 0, 4, 4),
    A4=(0, 0, 6, 6, 6, 6),
    A5=(0, 0, 0, 8, 8, 8),
    A6=(0, 4, 4, 4, 6, 6),
)
FLAGGED = dict(
    H1=(0, 0, 0, 0, 0, 0),
    H2=(0, 0, 0, 0, 0, 0),
    H3=(0, 0, 0, 0, 4, 4),
    H4=(0, 0, 0, 0, 0, 8),
    H5=(0, 0, 0, 0, 0, 0),
    H6=(0, 0, 0, 8, 8, 8),
    H7=(0, 0, 1, 1, 1, 1),
    H8=(0, 0, 8, 8, 8, 8),
)


class Published(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        got = evidence.verify(PACK, ROOT)
        assert got["verified"]
        cls.summary = got["summary"]

    def test_both_tables_of_the_front_page(self):
        policies = self.summary["policies"]
        for column, table in (("caught", CAUGHT), ("flagged", FLAGGED)):
            for kind, row in table.items():
                got = tuple(
                    policies[p]["kinds"][kind][column] for p in sorted(policies)
                )
                self.assertEqual(got, row, kind)
        refused = sum(
            e["kinds"][k]["refused"] for e in policies.values() for k in FLAGGED
        )
        self.assertEqual(refused, 0)
        self.assertEqual(
            [len(policies[p]["leaves_the_device"]) for p in sorted(policies)],
            [0, 2, 2, 4, 7, 11],
        )

    def test_the_statements_the_controls_and_the_farm(self):
        s = self.summary
        self.assertEqual(
            {n: v["verdict"] for n, v in s["statements"].items()},
            dict(H1="does_not_hold", H2="does_not_hold", H3="holds", H5="holds"),
        )
        self.assertEqual(
            s["controls"],
            dict(cloned_token_refused=True, ordinary_subscriber_never_flagged=True),
        )
        self.assertEqual(
            s["farm"], dict(linked_seats=8, by_minute=840, requests_admitted_before=420)
        )
        self.assertEqual((s["seats"], s["requests"]), (112, 7241))
        p1 = s["policies"]["P1"]["kinds"]
        self.assertEqual(p1["A2"]["refused"] + p1["A6"]["refused"], 320)
        self.assertEqual(p1["A6"]["abusive_admitted"], 240)

    def test_a_changed_pack_is_refused(self):
        with self.assertRaises(evidence.PackError):
            evidence.verify(PACK, "0" * 64)


if __name__ == "__main__":
    unittest.main()
