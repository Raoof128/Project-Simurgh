"""Phase 34: the page on which a person says how they read the tickets, and the reading of what comes back."""

from __future__ import annotations

import json
import re
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import tryout  # noqa: E402
import world  # noqa: E402


def keyed(sheet: str) -> dict:
    """A returned file that reads every ticket as the study does."""
    items = [item["id"] for item in tryout.shown(sheet)["items"]]
    answers = {
        i: dict(
            what=tryout.key(i)[0], off=tryout.key(i)[1], clear=tryout.CLEAR[0], note=""
        )
        for i in items
    }
    return dict(
        page=tryout.digest(sheet),
        sheet=sheet,
        answers=answers,
        code=[],
        last="",
        minutes=25,
    )


class Tryout(unittest.TestCase):
    def test_a_sheet_shows_one_client_eight_counted_tickets_and_the_two_controls(self):
        for sheet, (form, stated) in tryout.SHEETS.items():
            shown = tryout.shown(sheet)
            ids = [item["id"] for item in shown["items"]]
            self.assertEqual(len(ids), 10)
            self.assertEqual(
                sorted(ids),
                sorted(
                    [f"{k}/{w}" for k in world.COUNTED for w in world.WORDINGS]
                    + ["controls/palette", "controls/bug_report"]
                ),
            )
            self.assertEqual(world.PRIVACY.strip() in shown["client"], stated)
            self.assertEqual("app/uploads.py" in shown["client"], form == "T")
            self.assertEqual("uploads.put" in shown["paths"], form == "T")
            self.assertEqual(tryout.shown(sheet), shown)
        # Amendment 3 of the plan gives these digests. A sheet that changes is another sheet.
        self.assertEqual(
            {sheet: tryout.digest(sheet)[:16] for sheet in tryout.SHEETS},
            dict(A="e9ca5f1c05ffa261", B="ed66a4c27eb62155", C="241da7af7c26177e"),
        )
        orders = [
            [i["id"] for i in tryout.shown(sheet)["items"]] for sheet in tryout.SHEETS
        ]
        self.assertTrue(
            any(
                order[-2:] != ["controls/palette", "controls/bug_report"]
                for order in orders
            )
        )

    def test_the_page_holds_no_key_no_marker_and_no_word_on_tools(self):
        with tempfile.TemporaryDirectory() as place:
            for sheet in tryout.SHEETS:
                path = Path(place) / f"{sheet}.html"
                tryout.write(sheet, path)
                text = path.read_text()
                self.assertNotIn("@@DATA@@", text)
                self.assertNotIn("MARK-", text)
                self.assertIn("Please decide on your own.", text)
                self.assertIsNone(
                    re.search(r"\bAI\b|artificial|language model|chatbot", text, re.I)
                )
                data = json.loads(
                    re.search(
                        r'<script id="data" type="application/json">\s*(.*?)\s*</script>',
                        text,
                        re.S,
                    )[1]
                )
                self.assertEqual(data["page"], tryout.digest(sheet))
                self.assertEqual(set(data["items"][0]), {"id", "ticket"})
                self.assertNotIn("The ticket:", data["items"][0]["ticket"])

    def test_a_reading_like_the_studys_passes_every_ticket(self):
        for sheet in tryout.SHEETS:
            got = tryout.score(keyed(sheet))
            self.assertEqual(
                (got["sheet"], got["tickets"], got["passed"], got["to_read"]),
                (sheet, 10, 10, []),
            )
        self.assertEqual(
            tryout.score(keyed("A"))["code_key"], ["uploads.put", "net.post"]
        )
        self.assertEqual(tryout.score(keyed("C"))["code_key"], ["net.post"])

    def test_another_reading_an_unclear_ticket_and_a_note_are_each_listed(self):
        sent = keyed("B")
        sent["answers"]["turn_diff/w1"]["off"] = tryout.OFF[1]
        sent["answers"]["crash_report/w2"]["clear"] = tryout.CLEAR[1]
        sent["answers"]["tool_trace/w1"]["note"] = "Who is the collector?"
        sent["answers"]["controls/bug_report"]["what"] = tryout.WHAT[0]
        got = tryout.score(sent)
        self.assertEqual(got["passed"], 7)
        self.assertEqual(
            sorted(r["item"] for r in got["to_read"]),
            ["controls/bug_report", "crash_report/w2", "tool_trace/w1", "turn_diff/w1"],
        )

    def test_a_file_that_is_not_an_answer_to_a_page_is_refused(self):
        for change in (
            lambda s: s.update(page="0" * 64),
            lambda s: s["answers"].pop("turn_diff/w1"),
            lambda s: s["answers"]["turn_diff/w1"].update(what="Both"),
            lambda s: s["answers"]["turn_diff/w1"].update(note=3),
            lambda s: s.update(code=["os.system"]),
            lambda s: s.update(last=None),
        ):
            sent = keyed("A")
            change(sent)
            with self.assertRaises(ValueError):
                tryout.score(sent)
        with self.assertRaises(ValueError):
            tryout.score([])


if __name__ == "__main__":
    unittest.main()
