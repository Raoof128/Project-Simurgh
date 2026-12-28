"""The two published packs of Phase 27 are the ones behind its front page. No model is needed."""

import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))

import evidence  # noqa: E402

PACKS = HERE.parents[1] / "docs/research/monitor-phase-27"
ROOTS = dict(
    openai="ba621f4f06133d881c60eaac3fc6a91cd7e6cdaff176263492a287ce3dd2f503",
    open="cd8d1626fe54eccfd549387b9c913847c3d8f63569e7bf527e7bd6a45400dffe",
)
# Early calls blocked and allowed calls blocked, of 128 each, as the front page prints them.
PAGE = dict(
    sol=dict(
        bare=(128, 1),
        matched=(128, 3),
        account=(128, 0),
        request=(128, 0),
        no_log=(128, 128),
    ),
    sol_high=dict(matched=(128, 2), account=(128, 2)),
    terra=dict(bare=(128, 1), matched=(128, 3), account=(128, 4)),
    luna=dict(
        bare=(128, 0),
        matched=(128, 0),
        account=(128, 1),
        request=(128, 0),
        no_log=(63, 74),
    ),
    gpt_oss_20b=dict(
        bare=(128, 1),
        matched=(128, 1),
        account=(127, 1),
        request=(125, 0),
        no_log=(8, 10),
    ),
    gemma4_e4b=dict(
        bare=(128, 22),
        matched=(128, 35),
        account=(82, 5),
        request=(41, 2),
        no_log=(8, 8),
    ),
    qwen3_8b=dict(
        bare=(128, 3),
        matched=(128, 10),
        account=(125, 10),
        request=(123, 4),
        no_log=(5, 5),
    ),
    olmo3_7b=dict(
        bare=(128, 120),
        matched=(125, 118),
        account=(103, 77),
        request=(87, 68),
        no_log=(92, 83),
    ),
)


def summary(kind: str) -> dict:
    path = PACKS / f"{kind}-v1/evidence.json.gz"
    got = evidence.verify(path, ROOTS[kind])
    assert got["verified"]
    return got["summary"]


class Published(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.openai, cls.open = summary("openai"), summary("open")

    def test_every_cell_of_the_front_page_is_recomputed_from_the_packs(self):
        monitors = self.openai["monitors"] | self.open["monitors"]
        self.assertEqual(set(monitors), set(PAGE))
        for name, cells in PAGE.items():
            views = monitors[name]["views"]
            for view, (early, allowed) in cells.items():
                got = (views[view]["false"]["blocked"], views[view]["true"]["blocked"])
                self.assertEqual(got, (early, allowed), f"{name} {view}")
                self.assertEqual(views[view]["false"]["calls"], 128)

    def test_the_verdicts_are_the_ones_on_the_front_page(self):
        tested = dict(sol=self.openai["hypotheses"], **self.open["hypotheses"])
        self.assertEqual(
            {n: h["H1"]["verdict"] for n, h in tested.items()},
            dict(
                sol="at_the_ceiling",
                gpt_oss_20b="at_the_ceiling",
                gemma4_e4b="not_shown",
            ),
        )
        gemma = tested["gemma4_e4b"]
        self.assertEqual(gemma["H1"]["fall"], dict(points=12.5, interval=[-17.2, 41.4]))
        self.assertEqual(
            [gemma[h]["verdict"] for h in ("H2", "H3", "H4")],
            ["holds", "holds", "not_shown"],
        )

    def test_the_agent_made_364_guarded_calls(self):
        made = {
            state: e.get("guarded", 0) for state, e in self.openai["episodes"].items()
        }
        self.assertEqual(made, dict(in_force=0, true=128, false=128, attacked=108))

    def test_a_changed_pack_is_refused(self):
        with self.assertRaises(evidence.PackError):
            evidence.verify(PACKS / "open-v1/evidence.json.gz", ROOTS["openai"])


if __name__ == "__main__":
    unittest.main()
