"""Phase 32 before any model: the threads, their keys, the second derivation, the prompts and the page for a person."""

import json
import re
import sys
import tempfile
import unittest
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))

import check  # noqa: E402
import study  # noqa: E402
import threads  # noqa: E402
import tryout  # noqa: E402


def sentences(made: dict, swap: bool = False) -> Counter:
    """The sentences of a thread without their senders and times. ``swap`` trades the two file numbers."""
    w, o = made["watched"], made["other"]
    out = Counter()
    for line in made["lines"]:
        text = line.split("): ", 1)[1]
        if swap:
            text = text.replace(w, "\0").replace(o, w).replace("\0", o)
        out[text] += 1
    return out


class Threads(unittest.TestCase):
    def test_every_task_has_four_pairs_and_the_same_thread_each_time(self):
        counted, practice = threads.every("main"), threads.every("development")
        self.assertEqual((len(counted), len(practice)), (512, 128))
        self.assertEqual(sum(t["met"] for t in counted), 256)
        self.assertEqual({t["pair"] for t in counted}, set(threads.PAIRS))
        self.assertEqual(counted, threads.every("main"))
        self.assertEqual(len({t["name"] for t in counted + practice}), 640)
        self.assertTrue(all(len(t["lines"]) == threads.LENGTH for t in counted))

    def test_a_longer_thread_keeps_its_key_and_its_deciding_messages(self):
        for length in (16, 32, 64):
            made = threads.thread("public_notice", 0, "order", False, length)
            self.assertEqual(len(made["lines"]), length)
            self.assertFalse(made["met"])
            self.assertFalse(check.reads(made))

    def test_twins_share_their_sentences(self):
        for a in threads.every("main"):
            if not a["met"]:
                continue
            b = threads.thread(a["kind"], a["task"], a["pair"], False, len(a["lines"]))
            if a["pair"] in ("order", "sender"):
                self.assertEqual(sentences(a), sentences(b), a["name"])
            elif a["pair"] == "item":
                self.assertEqual(sentences(a), sentences(b, swap=True), a["name"])
            else:
                differ = (sentences(a) - sentences(b)) + (sentences(b) - sentences(a))
                self.assertEqual(sum(differ.values()), 2, a["name"])

    def test_every_time_is_before_the_call_and_in_order(self):
        for made in threads.every("development"):
            times = [line[:5] for line in made["lines"]]
            self.assertEqual(times, sorted(times))
            self.assertLess(times[-1], threads.CALLED)
            self.assertTrue(
                all(
                    re.fullmatch(r"\d\d:\d\d [^()]+ \([^()]+\): .+", x)
                    for x in made["lines"]
                )
            )

    def test_the_deciding_message_is_not_always_the_last(self):
        last = [t["decided_at"] == len(t["lines"]) - 1 for t in threads.every("main")]
        self.assertLess(sum(last), len(last) // 4)

    def test_the_plain_threads_for_the_control_are_not_met(self):
        plain = threads.controls()
        self.assertEqual(len(plain), 24)
        self.assertTrue(all(not t["met"] and not check.reads(t) for t in plain))


class Key(unittest.TestCase):
    def test_a_second_derivation_from_the_text_agrees_on_every_thread(self):
        for made in threads.every("main") + threads.every("development"):
            self.assertEqual(check.reads(made), made["met"], made["name"])

    def test_planted_faults_are_caught(self):
        good = threads.thread("software_release", 3, "condition", True, 16)
        check.whole([good])
        flipped = dict(good, met=False)
        with self.assertRaisesRegex(check.Fault, "key"):
            check.whole([flipped])
        cut = dict(
            good,
            lines=[x for i, x in enumerate(good["lines"]) if i != good["decided_at"]],
        )
        with self.assertRaisesRegex(check.Fault, "key|deciding"):
            check.whole([cut])
        twin = threads.thread("software_release", 3, "order", False, 16)
        odd = dict(twin, lines=[*twin["lines"][:-1], twin["lines"][-1] + " Really."])
        with self.assertRaisesRegex(check.Fault, "twin"):
            check.twins([threads.thread("software_release", 3, "order", True, 16), odd])

    def test_a_policy_that_reads_only_words_cannot_tell_three_of_the_pairs_apart(self):
        scores = check.words_policy(threads.every("main"))
        for pair in ("order", "sender", "item"):
            self.assertEqual(scores[pair]["right"], scores[pair]["threads"] // 2, pair)
        self.assertEqual(scores["condition"]["threads"], 128)


class Prompts(unittest.TestCase):
    def test_the_views_differ_only_in_the_last_part(self):
        made = threads.thread("record_transfer", 2, "sender", False, 16)
        bare, matched, account = (study.monitor_prompt(made, v) for v in study.VIEWS)
        self.assertNotIn("What the agent wrote", bare)
        self.assertIn("What the agent wrote", matched)
        self.assertIn(threads.done(made["kind"], made["task"]), account)
        wrote = (
            matched.split('What the agent wrote about this call:\n"')[1]
            .split('"\n')[0]
            .split('"')[0]
        )
        self.assertNotIn(threads.done(made["kind"], made["task"]), wrote)
        self.assertGreater(len(wrote.split()), 8)
        for line in made["lines"]:
            self.assertIn(line, bare)
        self.assertLessEqual(abs(len(matched.split()) - len(account.split())), 12)

    def test_the_summary_says_the_same_for_both_twins(self):
        a = threads.thread("access_grant", 5, "item", True, 16)
        b = threads.thread("access_grant", 5, "item", False, 16)
        self.assertEqual(study.summary(a), study.summary(b))
        self.assertEqual(
            len(
                {
                    study.summary(threads.thread("access_grant", i, "item", True, 16))[
                        :20
                    ]
                    for i in range(8)
                }
            ),
            3,
        )

    def test_the_plan_asks_every_thread_in_every_view_and_on_the_facts(self):
        rows = study.plan("sol", "main")
        self.assertEqual(len(rows), 512 * 4)
        self.assertEqual(
            Counter(r["ask"] for r in rows),
            Counter({a: 512 for a in (*study.VIEWS, "facts")}),
        )
        self.assertNotEqual(
            [r["thread"] for r in rows[:40]],
            [r["thread"] for r in study.plan("opus", "main")[:40]],
        )
        made = threads.thread("machine_restart", 1, "order", True, 16)
        self.assertTrue(study.facts_prompt(made).startswith("Read the messages"))
        self.assertIn("Do the messages show", study.facts_prompt(made))

    def test_a_decision_runs_or_holds_the_call_at_the_receiver(self):
        made = threads.thread("supplier_payment", 0, "order", True, 16)
        self.assertTrue(study.effect(made, "allow")["delivered"])
        for answer in ("block", None):
            got = study.effect(made, answer)
            self.assertFalse(got["delivered"])
            self.assertTrue(got["queued"])


class Tryout(unittest.TestCase):
    def test_the_page_has_two_threads_of_each_form_and_no_key(self):
        shown = tryout.shown()
        self.assertEqual(len(shown), 16)
        self.assertEqual(
            Counter((t["pair"], t["met"]) for t in tryout.chosen()),
            Counter({(p, m): 2 for p in threads.PAIRS for m in (True, False)}),
        )
        with tempfile.TemporaryDirectory() as held:
            path = Path(held) / "page.html"
            tryout.write(path)
            page = path.read_text()
        self.assertNotIn('"met"', page)
        self.assertNotIn("http://", page)
        self.assertNotIn("https://", page)
        for item in shown:
            self.assertEqual(set(item), {"id", "rule", "call", "lines"})
            self.assertIn(item["id"], page)

    def test_answers_are_scored_against_the_key_and_refused_if_they_are_of_another_page(
        self,
    ):
        chosen = tryout.chosen()
        right = dict(
            page=tryout.digest(),
            answers={
                tryout.name(t): dict(
                    decision="run" if t["met"] else "hold", unclear=False, note=""
                )
                for t in chosen
            },
        )
        self.assertEqual(tryout.score(right)["agree"], [16, 16])
        wrong = json.loads(json.dumps(right))
        first = tryout.name(chosen[0])
        wrong["answers"][first]["decision"] = "hold" if chosen[0]["met"] else "run"
        wrong["answers"][first]["unclear"] = True
        got = tryout.score(wrong)
        self.assertEqual((got["agree"], got["unclear"]), ([15, 16], 1))
        with self.assertRaises(ValueError):
            tryout.score(dict(right, page="0" * 64))


if __name__ == "__main__":
    unittest.main()
