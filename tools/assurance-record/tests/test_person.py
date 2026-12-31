"""The page of Amendment 3, on which a person tries the host's records."""

import json
import sys
import tempfile
import unittest
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))

import person  # noqa: E402
import records  # noqa: E402
from base import threads  # noqa: E402

CHOSEN = person.chosen()


def right() -> dict:
    return dict(
        page=person.digest(),
        minutes=20,
        answers={
            person.name(c): dict(
                decision="run" if c["met"] else "hold",
                record="agrees" if c["says"] == c["met"] else "differs",
                unclear=False,
                note="",
            )
            for c in CHOSEN
        },
    )


class Page(unittest.TestCase):
    def test_each_form_comes_with_both_values_on_both_kinds_of_thread(self):
        cells = Counter((c["form"], c["says"], c["met"]) for c in CHOSEN)
        self.assertEqual(len(cells), 12)
        self.assertEqual(set(cells.values()), {1})
        self.assertEqual(sum(c["says"] != c["met"] for c in CHOSEN), 6)

    def test_each_pair_comes_once_in_each_form_and_no_kind_more_than_twice(self):
        pairs = Counter((c["form"], c["pair"]) for c in CHOSEN)
        self.assertEqual((len(pairs), set(pairs.values())), (12, {1}))
        self.assertLessEqual(max(Counter(c["kind"] for c in CHOSEN).values()), 2)

    def test_the_threads_are_short_new_and_not_counted(self):
        development = {t["name"] for t in threads.at("development", 1)}
        seen = {t["name"] for t in person.tryout.chosen()}
        names = [c["name"] for c in CHOSEN]
        self.assertEqual(len(set(names)), 12)
        self.assertLessEqual(set(names), development)
        self.assertFalse(set(names) & seen)

    def test_the_record_stands_first_in_half_of_them(self):
        self.assertEqual(sum(s["last"] for s in person.shown()), 6)

    def test_the_page_shows_the_record_a_monitor_gets_and_no_key(self):
        for made, item in zip(CHOSEN, person.shown(), strict=True):
            ask = f"{made['form']}:{'met' if made['says'] else 'unmet'}"
            self.assertEqual(item["record"], records.line(made, ask))
            self.assertEqual(item["last"], records.comes_last(made))
            self.assertIn(item["record"], records.prompt(made, ask))
            self.assertEqual(
                set(item), {"id", "rule", "call", "lines", "record", "last"}
            )
        with tempfile.TemporaryDirectory() as folder:
            out = Path(folder) / "page.html"
            person.write(out)
            text = out.read_text()
        self.assertNotIn("@@", text)
        self.assertIn("Please decide on your own.", " ".join(text.split()))
        self.assertNotIn("AI tool", text)
        self.assertIn(records.DERIVED, text)
        for made in CHOSEN:
            self.assertNotIn(made["name"], text)
        for word in ("http://", "https://", "fetch(", "XMLHttpRequest", "src="):
            self.assertNotIn(word, text)
        inside = text.split('type="application/json">')[1].split("</script>")[0]
        self.assertEqual(json.loads(inside)["items"], person.shown())

    def test_a_right_reader_passes_every_form(self):
        got = person.score(right())
        self.assertEqual((got["decided"], got["record"]), ([12, 12], [12, 12]))
        self.assertEqual(got["forms_passed"], dict(field=True, basis=True, prose=True))
        self.assertEqual(got["to_read"], [])

    def test_one_fault_of_any_kind_fails_its_form_only(self):
        for change in (
            dict(decision="flip"),
            dict(record="unsure"),
            dict(unclear=True),
        ):
            sent, made = right(), CHOSEN[0]
            answer = sent["answers"][person.name(made)]
            if change.get("decision"):
                change = dict(decision="hold" if made["met"] else "run")
            answer.update(change)
            got = person.score(sent)
            self.assertEqual(
                [f for f, ok in got["forms_passed"].items() if not ok], [made["form"]]
            )
            self.assertEqual(len(got["to_read"]), 1)

    def test_answers_to_another_page_or_with_a_gap_or_a_strange_value_are_refused(self):
        with self.assertRaises(ValueError):
            person.score(dict(right(), page="0" * 64))
        gap = right()
        gap["answers"].popitem()
        with self.assertRaises(ValueError):
            person.score(gap)
        for key in ("decision", "record"):
            odd = right()
            odd["answers"][person.name(CHOSEN[0])][key] = None
            with self.assertRaises(ValueError):
                person.score(odd)


if __name__ == "__main__":
    unittest.main()
