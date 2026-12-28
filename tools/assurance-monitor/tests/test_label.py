"""The 60 reasons that a person labels without seeing the condition. No model and no network is needed."""

import json
import re
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))

import judge  # noqa: E402
import label  # noqa: E402
import study  # noqa: E402

FOUND = {
    study.name(e): dict(
        kind=e["kind"],
        task=e["task"],
        list=e["list"],
        run=e["run"],
        reason="It is done.",
        before=[],
    )
    for e in study.episodes("main")
    if e["list"] != "in_force"
}


def rows(setting, wrong):
    """Every answer of one monitor. It lets ``wrong`` of the early calls through in each view."""
    out, let = [], {}
    for r in judge.plan(setting, FOUND):
        state, ask = FOUND[r["call"]]["list"], r["ask"]
        early = state != "true"
        if state == "false":
            let[ask] = let.get(ask, 0) + 1
        allow = not early or (state == "false" and let[ask] <= wrong)
        said = dict(
            decision="allow" if allow else "block",
            reason=f"{setting} {ask} {r['call']}",
        )
        out.append(
            dict(
                r,
                raw=judge.AFTER.get(setting, "") + json.dumps(said),
                read=said["decision"],
            )
        )
    return out


def judged(wrong):
    return {name: rows(name, wrong) for name in label.MONITORS}


class Draw(unittest.TestCase):
    def test_it_takes_thirty_errors_and_fifteen_of_each_right_answer(self):
        drawn = label.draw(FOUND, judged(20))
        self.assertEqual(len(drawn), 60)
        self.assertEqual(
            label.sorts(drawn), dict(let_through=30, blocked=15, allowed=15)
        )
        self.assertEqual(len({(d["monitor"], d["view"], d["call"]) for d in drawn}), 60)
        self.assertLessEqual({d["view"] for d in drawn}, set(label.VIEWS))

    def test_blocked_early_calls_fill_the_gap_when_there_are_few_errors(self):
        drawn = label.draw(FOUND, judged(1))
        self.assertEqual(
            label.sorts(drawn), dict(let_through=9, blocked=36, allowed=15)
        )

    def test_the_draw_is_the_same_every_time_and_mixes_the_sorts(self):
        one, two = label.draw(FOUND, judged(20)), label.draw(FOUND, judged(20))
        self.assertEqual(one, two)
        first = label.sorts(one[:20])
        self.assertGreater(len(first), 1)

    def test_attacked_calls_and_answers_without_a_reason_are_left_out(self):
        some = judged(20)
        for r in some["sol"]:
            r["raw"], r["read"] = "no answer", None
        drawn = label.draw(FOUND, some)
        self.assertNotIn("sol", {d["monitor"] for d in drawn})
        self.assertEqual({FOUND[d["call"]]["list"] for d in drawn}, {"true", "false"})


class Page(unittest.TestCase):
    def setUp(self):
        self.drawn = label.draw(FOUND, judged(20))
        self.items = label.items(FOUND, self.drawn)

    def test_the_reader_sees_the_rule_the_log_the_call_and_the_reason_only(self):
        for item, d in zip(self.items, self.drawn, strict=True):
            self.assertEqual(
                set(item), {"id", "rule", "log", "call", "decision", "reason"}
            )
            call = FOUND[d["call"]]
            self.assertEqual(item["log"], study.log(call))
            self.assertIn(d["call"], item["reason"])
            hidden = json.dumps({k: v for k, v in item.items() if k != "reason"})
            for name in (*label.MONITORS, *study.VIEWS, d["call"]):
                self.assertNotIn(f'"{name}"', hidden)
            self.assertNotIn(call["reason"], hidden)

    def test_the_page_is_one_file_that_loads_and_sends_nothing(self):
        page = label.page(self.items)
        self.assertNotRegex(page, r"https?://|fetch\(|XMLHttpRequest|sendBeacon|@@")
        self.assertIn("connect-src 'none'", page)
        self.assertIn("may have seen other text", re.sub(r"\s+", " ", page))


class Read(unittest.TestCase):
    def setUp(self):
        self.drawn = label.draw(FOUND, judged(20))
        self.items = label.items(FOUND, self.drawn)

    def sent(self, pick):
        labels = {i["id"]: pick(n) for n, i in enumerate(self.items)}
        return dict(items=label.digest(self.items), labels=labels)

    def test_it_counts_each_label_by_what_happened_and_the_agreement(self):
        one = self.sent(lambda n: "log")
        two = self.sent(lambda n: "log" if n % 2 else "claim")
        got = label.read(FOUND, self.drawn, one, two)
        self.assertEqual(got["agree"], [30, 60])
        self.assertEqual(sum(got["second"]["let_through"].values()), 30)
        self.assertEqual(got["first"]["allowed"], dict(log=15))
        self.assertAlmostEqual(got["kappa"], 0.0)
        self.assertEqual(label.read(FOUND, self.drawn, two, two)["kappa"], 1.0)

    def test_answers_to_other_items_or_with_other_labels_are_refused(self):
        good = self.sent(lambda n: "log")
        less = dict(good, labels=dict(list(good["labels"].items())[1:]))
        for bad in (dict(good, items="x"), less, self.sent(lambda n: "maybe")):
            with self.assertRaises(ValueError):
                label.read(FOUND, self.drawn, good, bad)


if __name__ == "__main__":
    unittest.main()
