"""The page on which a person says if the honest kinds of seat look like real work."""

import json
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))

import person  # noqa: E402
from person import seats  # noqa: E402


def answers(**change) -> dict:
    given = {k: dict(looks="yes", knows=person.KNOWS[0], note="") for k in person.ABOUT}
    given.update(change)
    return dict(page=person.digest(), answers=given, missing="", minutes=12)


class Page(unittest.TestCase):
    def test_the_page_shows_every_honest_kind_and_no_abusive_one(self):
        honest = [k for k in seats.KINDS if k.startswith("H")]
        self.assertEqual([item["id"] for item in person.shown()], honest)
        self.assertEqual(len(honest), 8)

    def test_every_number_on_the_page_is_counted_from_the_scripts(self):
        shown = {item["id"]: item["counted"] for item in person.shown()}
        for kind, text in shown.items():
            made = [s for s in seats.every() if s["kind"] == kind]
            sizes = [len(s["requests"]) for s in made]
            self.assertIn(str(min(sizes)), text)
            self.assertIn(str(max(sizes)), text)
        self.assertIn("without anybody at the keyboard", shown["H3"])
        self.assertIn("100% of the requests without anybody", shown["H8"])
        self.assertNotIn("without anybody", shown["H1"])
        self.assertIn("1 device.", shown["H1"])

    def test_the_file_holds_the_kinds_and_no_result_of_the_study(self):
        with tempfile.TemporaryDirectory() as folder:
            out = Path(folder) / "page.html"
            person.write(out)
            text = out.read_text()
        self.assertNotIn("@@", text)
        self.assertIn("Please decide on your own.", " ".join(text.split()))
        self.assertNotIn("AI tool,", text)
        for word in ("flagged", "abusive", "truth", "Farm", "Gateway"):
            self.assertNotIn(word, text.split('<script id="data"')[1])
        data = json.loads(
            text.split('type="application/json">')[1].split("</script>")[0]
        )
        self.assertEqual(data["page"], person.digest())
        self.assertEqual(len(data["items"]), 8)

    def test_the_page_changes_its_digest_when_a_kind_is_described_otherwise(self):
        before = person.digest()
        kept = person.ABOUT["H1"]
        person.ABOUT["H1"] = (kept[0], kept[1] + " And more.")
        try:
            self.assertNotEqual(person.digest(), before)
        finally:
            person.ABOUT["H1"] = kept
        self.assertEqual(person.digest(), before)


class Score(unittest.TestCase):
    def test_a_plain_yes_on_every_kind_leaves_nothing_to_read(self):
        got = person.score(answers())
        self.assertEqual(
            got["looks"], {"yes": 8, "partly": 0, "no": 0, "cannot say": 0}
        )
        self.assertEqual((got["to_read"], got["knows_at_first_hand"]), ([], 8))

    def test_every_other_answer_and_every_note_is_read(self):
        got = person.score(
            answers(
                H3=dict(
                    looks="partly",
                    knows=person.KNOWS[1],
                    note="Nobody runs agents for 20 hours.",
                ),
                H5=dict(looks="yes", knows=None, note="Fine, but usually over a VPN."),
                H8=dict(looks="cannot say", knows=person.KNOWS[2], note=""),
            )
        )
        self.assertEqual(
            got["looks"], {"yes": 6, "partly": 1, "no": 0, "cannot say": 1}
        )
        self.assertEqual([r["kind"] for r in got["to_read"]], ["H3", "H5", "H8"])
        self.assertEqual(got["knows_at_first_hand"], 5)

    def test_answers_to_another_page_or_with_a_gap_are_refused(self):
        with self.assertRaises(ValueError):
            person.score(dict(answers(), page="0" * 64))
        short = answers()
        del short["answers"]["H7"]
        with self.assertRaises(ValueError):
            person.score(short)
        for bad in (
            dict(looks="maybe"),
            dict(looks="yes", knows="a friend told me"),
            dict(looks="no", note=7),
            [],
        ):
            with self.assertRaises(ValueError):
                person.score(answers(H2=bad))
        with self.assertRaises(ValueError):
            person.score(dict(answers(), missing=3))


if __name__ == "__main__":
    unittest.main()
