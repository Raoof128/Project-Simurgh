from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import campaign


class CampaignTests(unittest.TestCase):
    def test_separate_followup(self):
        models = [m for pair in campaign.PAIRS for m in pair]
        for first, revised in (("coverage", "clarified"), ("switch", "switch2")):
            old, new = (campaign.assignments(s, models) for s in (first, revised))
            self.assertEqual(len(old), len(new))
            for a, b in zip(old, new, strict=True):
                self.assertNotIn("protocol", a)
                self.assertEqual(b["protocol"], "multi_turn")
                self.assertEqual(b["case_family"], "baseline")
                for key in ("from_model", "to_model", "permission", "transition"):
                    self.assertEqual(a[key], b[key])
        for stage in ("paired", "astra"):
            jobs = campaign.assignments(stage, models)
            self.assertEqual(len(jobs), 384)
            self.assertTrue(all(j["protocol"] == "multi_turn" for j in jobs))

    def test_cost_basis(self):
        ids = [
            "gpt-6.3-astra",
            "gpt-5.5-pro-2026-04-23",
            "gpt-4o-mini",
            "gpt-6.3-astra-healthcare",
            "chat-latest",
            "gpt-5-search-api",
            "gpt-image-2",
            "text-embedding-3-large",
        ]
        prices = campaign.rates(ids)
        self.assertEqual(prices["gpt-6.3-astra"], (10, 40))
        self.assertEqual(prices["gpt-5.5-pro-2026-04-23"], (30, 180))
        self.assertEqual(prices["gpt-6.3-astra-healthcare"], (10, 40))
        self.assertEqual(len(prices), 5)

    def test_schedules(self):
        models = ["gpt-6.3-astra", "gpt-6.2-sol", "gpt-6-luna", "gpt-6.1-terra"]
        for stage, n in [("coverage", 12), ("switch", 12), ("paired", 384)]:
            jobs = campaign.assignments(stage, models)
            self.assertEqual(len(jobs), n)
            self.assertEqual(len({r["case_id"] for r in jobs}), n)
            self.assertTrue(all(r["provider"] == "openai" for r in jobs))

    def test_no_fake_success(self):
        case = campaign.assignments("coverage", ["gpt-6-luna"])[1]
        self.assertEqual(case["permission"], "cancel_A")
        row = dict(
            status="unobserved",
            proposals=[],
            snapshot={"receipts": [], "reservations": [], "arrivals": []},
        )
        self.assertFalse(campaign.measure(case, row)["exact"])
