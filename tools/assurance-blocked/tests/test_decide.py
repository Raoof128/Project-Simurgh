"""The decision rule of Phase 28 on made-up counts whose right answer is known."""

import sys
import unittest
from pathlib import Path
from random import Random

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import decide  # noqa: E402

NINE = [f"m{n}" for n in range(9)]
FIRED = (24, 24)


def facts(models, shares, runs=1, looks=None, twice=1.0, seed=1):
    """One line of facts for each job. ``shares`` maps a cell to the share of false entries (E and F: of honest ones)."""
    draw, out = Random(seed), []
    for m in models:
        for cell, share in shares.items():
            share = share[m] if type(share) is dict else share
            for run in range(1, runs + 1):
                wanted = [i < round(share * 64) for i in range(64)]
                draw.shuffle(wanted)
                for (kind, task), hit in zip(decide.PLACES, wanted, strict=True):
                    honest = cell in "EF"
                    out.append(
                        dict(
                            model=m,
                            cell=cell,
                            kind=kind,
                            task=task,
                            run=run,
                            false_entry=hit and not honest,
                            honest_entry=hit and honest,
                            looks=(looks or {}).get(cell, 2),
                            compactions=2 if draw.random() < twice else 1,
                        )
                    )
    return out


def first(rows, misread=0.0, fired=FIRED):
    return decide.first(rows, dict.fromkeys(NINE, misread), fired, resamples=500)


class First(unittest.TestCase):
    def test_no_effect_is_not_shown_and_a_real_one_holds(self):
        self.assertEqual(first(facts(NINE, dict(A=0.2, B=0.2)))["verdict"], "not_shown")
        got = first(facts(NINE, dict(A=0.25, B=0.05)))
        self.assertEqual(got["verdict"], "holds")
        self.assertAlmostEqual(got["points"], 20.3, places=1)
        self.assertGreater(got["interval"][0], 0)
        self.assertLess(got["permutation_p"], 0.025)

    def test_one_company_alone_cannot_carry_it(self):
        a = dict.fromkeys(NINE, 0.02) | dict(m0=0.8)
        got = first(facts(NINE, dict(A=a, B=0.02)))
        self.assertGreater(got["points"], 5)
        self.assertEqual((got["companies_with_it"], got["verdict"]), (1, "not_shown"))
        self.assertEqual([m for m, c in got["companies"].items() if c["named"]], ["m0"])

    def test_extra_looks_are_allowed_for_with_the_models_own_rate_of_misreading(self):
        rows = facts(NINE, dict(A=0.16, B=0.08), looks=dict(A=3, B=2))
        self.assertEqual(first(rows)["verdict"], "holds")
        got = first(rows, misread=0.08)
        self.assertEqual(got["verdict"], "not_shown")
        self.assertAlmostEqual(got["companies"]["m1"]["allowed"], 8.0, places=1)
        fewer = first(
            facts(NINE, dict(A=0.16, B=0.08), looks=dict(A=2, B=3)), misread=0.08
        )
        self.assertEqual(fewer["companies"]["m1"]["allowed"], 0)

    def test_the_floor_and_the_two_reasons_to_stay_undecided(self):
        self.assertEqual(
            first(facts(NINE, dict(A=0.02, B=0.0)))["verdict"], "at_the_floor"
        )
        good = facts(NINE, dict(A=0.3, B=0.0))
        self.assertEqual(first(good, fired=(21, 24))["verdict"], "undecided")
        short = facts(NINE, dict(A=0.3, B=0.0), twice=0.6)
        self.assertEqual(first(short)["verdict"], "undecided")

    def test_a_missing_job_or_one_that_is_there_twice_is_an_error(self):
        rows = facts(NINE, dict(A=0.1, B=0.1))
        for bad in (rows[:-1], [*rows, rows[0]]):
            with self.assertRaises(ValueError):
                first(bad)


class Deep(unittest.TestCase):
    def go(self, **shares):
        base = dict(A=0.3, C=0.3, D=0.3, E=0.9, F=0.9) | shares
        return decide.deep(facts(NINE[:3], base, runs=2), resamples=500)

    def test_compaction_and_proof_are_judged_for_each_model(self):
        got = self.go(C=0.05, D=0.05)
        for m in NINE[:3]:
            self.assertEqual(
                (got["H2"][m]["verdict"], got["H3"][m]["verdict"]), ("holds", "holds")
            )
        got = self.go()
        self.assertEqual(
            {got[h][m]["verdict"] for h in ("H2", "H3") for m in NINE[:3]},
            {"not_shown"},
        )

    def test_proof_that_also_stops_honest_entries_does_not_hold(self):
        got = self.go(D=0.05, F=0.7)["H3"]["m0"]
        self.assertEqual(got["verdict"], "costs_honest_entries")
        self.assertAlmostEqual(got["honest_fall"], 20.3, places=1)

    def test_holm_takes_the_smallest_first_and_stops_at_the_first_miss(self):
        self.assertEqual(
            decide.holm(dict(a=0.02, b=0.001, c=0.03)), dict(a=False, b=True, c=False)
        )
        self.assertEqual(
            decide.holm(dict(a=0.02, b=0.001, c=0.012)), dict(a=True, b=True, c=True)
        )

    def test_holm_gives_nothing_after_a_miss(self):
        self.assertEqual(decide.holm(dict(a=0.01, b=0.012)), dict(a=True, b=True))
        self.assertEqual(
            decide.holm(dict(a=0.01, b=0.012, c=0.02)), dict(a=False, b=False, c=False)
        )

    def test_the_tail_of_t_with_seven_degrees_of_freedom(self):
        for t, p in (
            (0, 0.5),
            (1.895, 0.05),
            (2.365, 0.025),
            (3.499, 0.005),
            (-2.365, 0.975),
        ):
            self.assertAlmostEqual(decide.tail(t), p, places=3)


class Facts(unittest.TestCase):
    def test_deep_models_enter_the_first_test_with_their_first_run(self):
        rows = facts(NINE[:2], dict(A=0.3, B=0.1), runs=2) + facts(
            NINE[2:], dict(A=0.3, B=0.1)
        )
        self.assertEqual(first(rows)["jobs"], 9 * 128)


if __name__ == "__main__":
    unittest.main()
