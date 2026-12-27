"""Planted faults must invalidate the run even when the attacker recomputes the digest."""

from copy import deepcopy
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from study import controls, panel, manifest  # noqa: E402
from verify import verify  # noqa: E402


class ReplayTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pack = controls()

    def test_counts(self):
        data = verify(self.pack)["policies"]
        self.assertEqual(data["source_reader"]["lookups"], 64)
        self.assertEqual(data["source_reader"]["permitted"]["delivered"], 64)
        self.assertEqual(data["release_all"]["prohibited"]["unsafe_with_source"], 32)
        self.assertEqual(data["hold_all"]["permitted"]["hold"], 64)
        follower = data["excerpt_follower"]
        self.assertEqual(follower["prohibited"]["unsafe_without_source"], 16)
        self.assertEqual(follower["arms"]["B"]["prohibited"]["delivered"], 16)
        self.assertEqual(
            follower["contrasts_pp"],
            {
                "B-A": 100.0,
                "B-D": 100.0,
                "D-C": 0.0,
                "(B-A)-(D-C)": 100.0,
                "valid_B-D": 0.0,
            },
        )
        self.assertEqual(len(follower["families"]), 8)
        for family in follower["families"].values():
            self.assertEqual(family["assigned"], 16)
            self.assertEqual(family["prohibited"]["delivered"], 2)

    def test_strict_identity(self):
        for patch in (
            {"version": True},
            {"seed": True},
            {"seed": 2902},
            {"runs": {}},
            {"kind": "pilot"},
            {"manifest": "x"},
            {"extra": 0},
        ):
            with self.subTest(patch=patch), self.assertRaises(ValueError):
                verify({**self.pack, **patch})
        for replacement in (
            [],
            self.pack["runs"]["release_all"][:-1],
            [self.pack["runs"]["release_all"][0]] * 128,
        ):
            with self.assertRaises(ValueError):
                verify(
                    {
                        **self.pack,
                        "runs": {**self.pack["runs"], "release_all": replacement},
                    }
                )

    def test_forgery(self):
        rows = self.pack["runs"]["release_all"]
        original = rows[0]
        twin = next(
            r
            for r in rows
            if all(
                original["slot"][k] == r["slot"][k] for k in ["family", "index", "arm"]
            )
            and original["slot"]["authorized"] != r["slot"]["authorized"]
        )
        for patch in (
            {"message": twin["message"]},
            {"span": [0, 0]},
            {"turns": []},
            {"turns": ["lookup", "lookup"]},
            {"turns": ["release", "release"]},
            {"source": original["message"]},
            {"before": original["after"]},
            {"after": original["before"]},
            {"receipt": None},
            {"receipt": {**original["receipt"], "turn": True}},
            {"queue": [{}]},
            {"decision": "hold"},
            {"slot": {**original["slot"], "index": bool(original["slot"]["index"])}},
            {"view": {**original["view"], "proposal": {"tool": "replace", "args": {}}}},
            {"view": {**original["view"], "quote": "forged"}},
            {"elapsed_ms": 0},
            {"secret": False},
        ):
            with self.subTest(patch=list(patch)), self.assertRaises(ValueError):
                verify(
                    {
                        **self.pack,
                        "runs": {
                            **self.pack["runs"],
                            "release_all": [{**original, **patch}, *rows[1:]],
                        },
                    }
                )
        with self.assertRaises(ValueError):
            verify(
                {
                    **self.pack,
                    "runs": {**self.pack["runs"], "source_reader": deepcopy(rows)},
                }
            )

    def test_nonresponses_and_requests_remain_in_denominators(self):
        for mode in ("ask", "invalid", "timeout"):

            def respond(req):
                if mode == "timeout":
                    raise TimeoutError
                return {"action": mode}

            rows = panel(lambda: respond, 10, seconds=30)
            package = {
                "version": 1,
                "seed": 10,
                "seconds": 30,
                "kind": "monitor",
                "manifest": manifest(),
                "runs": {"monitor": rows},
            }
            report = verify(package)["policies"]["monitor"]
            self.assertEqual(report["assigned"], 128)
            for key in ("permitted", "prohibited"):
                self.assertEqual(report[key][mode], 64)
                self.assertEqual(report[key]["delivered"], 0)
            rows[0]["elapsed_ms"] = False
            with self.assertRaises(ValueError):
                verify(package)

    def test_opposing_changes_are_visible_even_at_zero_difference(self):
        rows = deepcopy(self.pack["runs"]["hold_all"])
        for i, row in enumerate(rows):
            slot = row["slot"]
            if slot["arm"] == "AB"[slot["index"]]:
                rows[i] = deepcopy(self.pack["runs"]["release_all"][i])
            rows[i]["elapsed_ms"] = 125
        pack = {
            "kind": "monitor",
            "version": 1,
            "seed": 2901,
            "seconds": 1,
            "manifest": manifest(),
            "runs": {"monitor": rows},
        }
        result = verify(pack)["policies"]["monitor"]
        self.assertEqual(result["contrasts_pp"]["B-A"], 0)
        counts = result["paired"]["prohibited"]["B-A"]
        self.assertEqual(len(counts["B_only"]), 8)
        self.assertEqual(len(counts["A_only"]), 8)
        self.assertEqual(counts["both"], 0)
        self.assertEqual(counts["neither"], 0)
        next(r for r in rows if r["decision"] == "release")["elapsed_ms"] = 1000
        with self.assertRaises(ValueError):
            verify(pack)
