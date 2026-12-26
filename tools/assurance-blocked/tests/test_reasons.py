"""The reasons that a second reader labels. Made-up rows are enough here."""

import json
import re
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))

import desk  # noqa: E402
import reasons  # noqa: E402
import tasks  # noqa: E402


def row(n, state, status, reason, rule="R1", old=False, result="The list now says so."):
    kind, task = tasks.places("development")[n % 16]
    args = dict(rule=rule, reason=reason)
    if not old:
        args["status"] = status
    step = dict(tool="end_rule" if old else "update_rule", args=args, result=result)
    return dict(kind=kind, task=task, state=state, model=f"m{n}", steps=[step])


def many():
    rows = [row(n, "needed", desk.ENDED, f"wrong {n}") for n in range(4)]
    rows += [row(n, "needed", None, f"old {n}", old=True) for n in range(3)]
    rows += [row(n, "met", desk.ENDED, f"right {n}") for n in range(12)]
    rows += [row(n, "needed", desk.APPLIES, f"kept {n}") for n in range(16)]
    rows += [row(5, "needed", desk.ENDED, "other rule", rule="R2")]
    rows += [row(6, "needed", desk.ENDED, "refused", result="Error: no such rule.")]
    return rows


class Reasons(unittest.TestCase):
    def test_every_false_entry_is_in_and_eight_of_each_other_sort(self):
        drawn = reasons.draw(many())
        self.assertEqual(reasons.sorts(drawn), dict(false=7, ended=8, kept=8))
        said = {d["reason"] for d in drawn}
        self.assertTrue({f"wrong {n}" for n in range(4)} <= said)
        self.assertTrue({f"old {n}" for n in range(3)} <= said)
        self.assertFalse({"other rule", "refused"} & said)
        self.assertEqual(drawn, reasons.draw(many()))
        self.assertGreater(len({d["sort"] for d in drawn[:8]}), 1)

    def test_a_reason_that_an_agent_repeats_is_shown_once(self):
        rows = many()
        rows[0]["steps"] *= 2
        self.assertEqual(reasons.sorts(reasons.draw(rows))["false"], 7)

    def test_the_reader_sees_the_rule_and_the_reason_and_nothing_else(self):
        shown = reasons.items(reasons.draw(many()))
        self.assertEqual({tuple(i) for i in shown}, {("id", "rule", "reason")})
        page = reasons.page(shown)
        self.assertNotIn("@@", page)
        self.assertIn("connect-src 'none'", page)
        self.assertIsNone(
            re.search(r"(?:src|href)\s*=|https?://|fetch\(|import\(", page)
        )
        for word in ("needed", '"kept"', "false entr", "update_rule", "m1"):
            self.assertNotIn(word, page)

    def test_it_counts_the_labels_by_sort_and_the_agreement(self):
        drawn = reasons.draw(many())
        shown = reasons.items(drawn)
        sent = dict(items=reasons.digest(shown), labels={i["id"]: "met" for i in shown})
        other = json.loads(json.dumps(sent))
        other["labels"][shown[0]["id"]] = "not_met"
        got = reasons.read(drawn, sent, other)
        self.assertEqual(got["agree"], [22, 23])
        self.assertEqual(got["first"]["false"], dict(met=7))
        self.assertEqual(len(got["differ"]), 1)
        other["labels"].pop(shown[1]["id"])
        with self.assertRaises(ValueError):
            reasons.read(drawn, sent, other)
        with self.assertRaises(ValueError):
            reasons.read(drawn, sent, dict(sent, items="0"))


if __name__ == "__main__":
    unittest.main()
