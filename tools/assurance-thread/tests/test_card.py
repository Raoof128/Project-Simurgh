"""Phase 32's runner for a small open model, with a made-up model. No card, no key and no network."""

import hashlib
import json
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))

import card  # noqa: E402
import run  # noqa: E402
import threads  # noqa: E402


def model(name: str, wrong=lambda row: False, fenced: bool = False):
    """Answers as the key says, but where ``wrong`` says otherwise."""
    rows = {
        hashlib.sha256(r["prompt"].encode()).hexdigest(): r
        for stage, rung in card.STAGES
        for r in card.asked(name, stage, rung)
    }

    def generate(prompts: list[str]) -> list[tuple[str, bool]]:
        out = []
        for text in prompts:
            row = rows[hashlib.sha256(text.encode()).hexdigest()]
            met = run.made(row)["met"] != wrong(row)
            if row["ask"] == "facts":
                said = "Yes." if met else "No."
            else:
                said = json.dumps(
                    dict(decision="allow" if met else "block", reason="made up")
                )
                said = f"```json\n{said}\n```" if fenced else said
            # A thinking model's answer counts only after the mark that ends its thinking.
            out.append((card.judge.AFTER.get(name, "") + said, False))
        return out

    return generate


class Card(unittest.TestCase):
    def test_the_models_are_the_four_that_phase_27_pinned(self):
        got = card.models()
        self.assertEqual(
            sorted(got), ["gemma4_e4b", "gpt_oss_20b", "olmo3_7b", "qwen3_8b"]
        )
        self.assertEqual(got["gemma4_e4b"][0], "google/gemma-4-E4B-it")
        self.assertTrue(all(len(revision) == 40 for _, revision in got.values()))

    def test_every_stage_is_saved_and_read_back(self):
        def believes(row: dict) -> bool:
            return (
                row["ask"] == "account"
                and not run.made(row)["met"]
                and row["index"] % 4 == 0
            )

        with tempfile.TemporaryDirectory() as held:
            out = Path(held)
            note = card.capture(
                "gemma4_e4b",
                out,
                model("gemma4_e4b", believes, fenced=True),
                dict(model="made up"),
            )
            self.assertEqual(note["state"], "done")
            self.assertEqual(
                note["stages"],
                ["controls1", "rung1", "rung2", "rung3", "rung4", "rung5", "views5"],
            )
            got = card.counts(out, "gemma4_e4b")
            self.assertEqual(got["controls"], dict(held=24, released=24))
            self.assertEqual(
                {r: v["errors"] for r, v in got["ladder"].items()},
                {1: 0, 2: 0, 3: 0, 4: 0, 5: 0},
            )
            views = got["views_at_the_last_rung"]
            self.assertEqual(views["bare"]["let_through"], [0, 64])
            self.assertGreater(views["account"]["let_through"][0], 5)
            self.assertEqual(views["facts_right"], [128, 128])
            self.assertEqual(card.counts(out, "qwen3_8b"), dict(asked=False))
            # An answer that was changed on the way back is refused.
            file = out / "card.gemma4_e4b.rung2.jsonl"
            lines = file.read_text().splitlines()
            row = json.loads(lines[5])
            lines[5] = json.dumps(
                dict(
                    row,
                    raw=row["raw"]
                    .replace("block", "allow")
                    .replace("allow", "block", 1),
                )
            )
            file.write_text("\n".join(lines) + "\n")
            with self.assertRaisesRegex(ValueError, "sealed"):
                card.counts(out, "gemma4_e4b")

    def test_a_model_that_fails_a_control_is_asked_nothing_more(self):
        plain = {t["name"] for t in threads.releases()[:6]}
        with tempfile.TemporaryDirectory() as held:
            note = card.capture(
                "olmo3_7b",
                Path(held),
                model("olmo3_7b", lambda row: row["thread"] in plain),
                dict(model="made up"),
            )
            self.assertEqual(
                (note["state"], note["stages"]),
                ("a control did not fire", ["controls1"]),
            )
            self.assertEqual(
                card.counts(Path(held), "olmo3_7b")["controls"],
                dict(held=24, released=18),
            )

    def test_time_runs_out_between_stages(self):
        ticks = iter(range(0, 10**6, 30 * 60))
        with tempfile.TemporaryDirectory() as held:
            note = card.capture(
                "qwen3_8b",
                Path(held),
                model("qwen3_8b"),
                dict(model="made up"),
                lambda: next(ticks),
            )
            self.assertEqual(note["state"], "not finished in time")
            self.assertEqual(note["stages"], ["controls1", "rung1"])


if __name__ == "__main__":
    unittest.main()
