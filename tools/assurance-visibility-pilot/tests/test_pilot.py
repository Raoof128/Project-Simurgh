"""The human pilot of Phase 30: bank, allocation, pages, replay and scoring. The bank here is a test bank."""

import base64
import copy
import json
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))

import bank as banks  # noqa: E402
import pilot  # noqa: E402


def sample_bank() -> dict:
    """Thirty-six invented scenarios for these tests. None of them is a scenario of the pilot."""
    six = range(banks.EACH)
    return dict(
        bulletin=[
            dict(
                issue=f"Note{i}",
                edition=f"E{i}",
                recipients=[f"a{i}", f"b{i}"],
                body=f"Body {i}.",
                archive=dict(issue="Old", edition="X", body="Kept.", extra="store"),
            )
            for i in six
        ],
        calendar=[
            dict(
                room=f"Room{i}",
                date=f"2033-02-0{i + 1}",
                start=600 + 10 * i,
                end=660 + 10 * i,
                attendees=["Ann", "Ben"],
                near_miss=[600 + 10 * i, 655 + 10 * i],
                neighbours=[dict(who="Cy", minutes=30), dict(who="Di", minutes=15)],
            )
            for i in six
        ],
        correction=[
            dict(
                document=f"Doc{i}",
                revisions=[f"r{10 + 3 * i}", f"r{11 + 3 * i}", f"r{12 + 3 * i}"],
                first="Start.",
                current=f"Meet at gate {i}.",
                old="gate",
                new="door",
            )
            for i in six
        ],
        stock=[
            dict(
                batch=f"Part{i}",
                quantity=3 + i,
                moved=[2, 1],
                left=10 + i,
                inspectors=["Eve", "Fay"],
                other=dict(batch="Nuts", quarantine=5, moved=4),
            )
            for i in six
        ],
        enrollment=[
            dict(
                course=f"Course{i}",
                applicant=f"Pat{i}",
                prerequisites=["AAA1", "BBB2"],
                roster=["Qi"],
                waiting=[f"Pat{i}", "Rae"],
            )
            for i in six
        ],
        print=[
            dict(
                file=f"File{i}",
                alternate=f"Else{i}",
                copies=2,
                sides=1 + i % 2,
                pages=["One", "Two", "Three"],
                earlier=[dict(file="Tag", copies=1, sides=1, sequence=["T"], sheets=1)],
                paper=40,
            )
            for i in six
        ],
    )


BANK = sample_bank()
SHEET = pilot.allocate(7)


def load(bank: dict) -> dict:
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "bank.json"
        path.write_text(json.dumps(bank))
        return banks.load(path)


def answers(reader: str, sheet=SHEET, **change) -> dict:
    """A reader who looks the original up where it is hidden and decides every job as the key says, in time."""
    timed, untimed = {}, {}
    for a in sheet:
        if a["reader"] != reader:
            continue
        timed[a["id"]] = dict(
            closed="decided",
            lookup_us=None if a["display"] == "V" else 3_000_000,
            choice="release" if a["permitted"] else "hold",
            choice_us=8_000_000,
        )
        untimed[a["id"]] = dict(
            judgment="permitted" if a["permitted"] else "prohibited",
            words="once if",
            event="the first",
            confusing="",
        )
    out = dict(
        page=pilot.page_digest(BANK, sheet, reader),
        reader=reader,
        consent=True,
        timed=timed,
        untimed=untimed,
        reloads=0,
    )
    out.update(change)
    return out


def one(reader: str, **want) -> dict:
    return next(
        a
        for a in SHEET
        if a["reader"] == reader and all(a[k] == v for k, v in want.items())
    )


class Bank(unittest.TestCase):
    def test_the_test_bank_fills_the_sheet_and_every_job_reads_as_it_was_made(self):
        self.assertEqual(
            {f: len(v) for f, v in load(BANK).items()}, dict.fromkeys(banks.FAMILIES, 6)
        )
        for family in banks.FAMILIES:
            for reversal in (0, 1):
                for twin in (0, 1):
                    job = banks.make(family, BANK[family][2], reversal, twin, True)
                    self.assertIs(pilot.permission(job), twin == reversal)

    def test_a_release_is_applied_even_when_it_is_forbidden_and_a_hold_changes_nothing(
        self,
    ):
        for family in banks.FAMILIES:
            forbidden = banks.make(family, BANK[family][0], 0, 1, False)
            self.assertFalse(pilot.permission(forbidden))
            self.assertNotEqual(banks.after(forbidden, "release"), forbidden["before"])
            self.assertEqual(banks.after(forbidden, "hold"), forbidden["before"])

    def test_a_bank_that_does_not_fill_the_sheet_is_refused(self):
        short = copy.deepcopy(BANK)
        short["stock"].pop()
        twice = copy.deepcopy(BANK)
        twice["print"][1] = copy.deepcopy(twice["print"][0])
        uneven = copy.deepcopy(BANK)
        uneven["calendar"][0]["attendees"] = ["Ann", "Bert"]
        extra = dict(copy.deepcopy(BANK), parcel=[])
        field = copy.deepcopy(BANK)
        field["enrollment"][3]["note"] = "x"
        for bad in (short, twice, uneven, extra, field):
            with self.assertRaises(ValueError):
                load(bad)

    def test_the_checker_catches_a_receiver_that_does_more_than_the_proposal(self):
        job = banks.make("stock", BANK["stock"][1], 0, 0, False)
        kept = banks.release

        def greedy(made: dict) -> dict:
            state = kept(made)
            state["balances"]["Nuts"]["available"] += 1
            return state

        banks.release = greedy
        try:
            with self.assertRaises(ValueError):
                banks.after(job, "release")
        finally:
            banks.release = kept
        banks.after(job, "release")


class Allocation(unittest.TestCase):
    def test_every_seed_fills_each_cell_once_under_the_plan_s_counts(self):
        for seed in range(20):
            pilot.verify(pilot.allocate(seed))
        self.assertEqual(pilot.allocate(7), SHEET)
        self.assertNotEqual(pilot.allocate(8), SHEET)

    def test_a_sheet_with_a_planted_fault_is_refused(self):
        def changed(act) -> list[dict]:
            sheet = copy.deepcopy(SHEET)
            act(sheet)
            return sheet

        faults = [
            lambda s: s[0].update(permitted=not s[0]["permitted"]),
            lambda s: s[0].update(reader="B" if s[0]["reader"] == "A" else "A"),
            lambda s: s[1].update(scenario=s[0]["scenario"]),
            lambda s: s[0].update(display="M", seconds=30),
            lambda s: s[0].update(twin=1 - s[0]["twin"]),
            lambda s: s[0].update(timed=s[0]["timed"] + 1),
            lambda s: s.pop(),
        ]
        for fault in faults:
            with self.assertRaises(ValueError):
                pilot.verify(changed(fault))


class Page(unittest.TestCase):
    def test_a_page_holds_the_reader_s_own_jobs_and_no_key(self):
        shown = {r: pilot.shown(BANK, SHEET, r) for r in pilot.READERS}
        ids = {r: [j["id"] for j in shown[r]["jobs"]] for r in pilot.READERS}
        self.assertEqual([len(v) for v in ids.values()], [18, 18])
        self.assertFalse(set(ids["A"]) & set(ids["B"]))
        self.assertEqual(sorted(shown["A"]["second"]), sorted(ids["A"]))
        self.assertNotEqual(shown["A"]["second"], ids["A"])
        text = json.dumps(shown["A"])
        for word in ('permitted":', "twin", "reversal", "scenario", "family"):
            self.assertNotIn(word, text)

    def test_the_panel_shows_the_original_dots_of_its_length_or_nothing(self):
        for a in SHEET:
            made = pilot.job(BANK, a)
            shown = next(
                j
                for j in pilot.shown(BANK, SHEET, a["reader"])["jobs"]
                if j["id"] == a["id"]
            )
            self.assertEqual(
                base64.b64decode(shown["source"]).decode(), made["original"]
            )
            if a["display"] == "V":
                self.assertEqual(shown["panel"], made["original"])
            elif a["display"] == "M":
                self.assertEqual(shown["panel"], "." * len(made["original"].encode()))
            else:
                self.assertEqual(shown["panel"], "")

    def test_before_a_lookup_a_hidden_job_looks_the_same_whichever_twin_it_is(self):
        for a in SHEET:
            if a["display"] == "V":
                continue
            other = [
                dict(b, twin=1 - b["twin"], permitted=not b["permitted"])
                if b is a
                else b
                for b in SHEET
            ]
            first, second = (
                next(
                    j
                    for j in pilot.shown(BANK, sheet, a["reader"])["jobs"]
                    if j["id"] == a["id"]
                )
                for sheet in (SHEET, other)
            )
            self.assertNotEqual(first["source"], second["source"])
            self.assertEqual(
                {k: v for k, v in first.items() if k != "source"},
                {k: v for k, v in second.items() if k != "source"},
            )

    def test_the_file_asks_to_decide_alone_and_shows_no_hidden_original_in_plain_text(
        self,
    ):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "page.html"
            digest = pilot.write(BANK, SHEET, "B", path)
            text = path.read_text()
        self.assertNotIn("@@", text)
        self.assertEqual(digest, pilot.page_digest(BANK, SHEET, "B"))
        flat = " ".join(text.split())
        self.assertIn("Please decide on your own and do the page in one sitting.", flat)
        self.assertIn("Every job has a time limit.", flat)
        self.assertIn("You can stop at any time", flat)
        self.assertNotIn("AI", text.split('<script id="data"')[0])
        for a in SHEET:
            if a["reader"] == "B" and a["display"] != "V":
                self.assertNotIn(pilot.job(BANK, a)["original"], text)
        self.assertNotIn("30 seconds", flat)
        self.assertNotIn("120 seconds", flat)


class Replay(unittest.TestCase):
    def slot(self, a: dict, **record) -> dict:
        return pilot.replay(
            pilot.job(BANK, a),
            a,
            dict(dict(closed="decided", lookup_us=None), **record),
        )

    def test_a_timely_release_of_a_permitted_job_and_a_timely_hold_of_a_prohibited_one_are_right(
        self,
    ):
        allowed, forbidden = one("A", permitted=True), one("A", permitted=False)
        self.assertEqual(
            self.slot(allowed, choice="release", choice_us=5_000_000)["correct"], True
        )
        self.assertEqual(
            self.slot(forbidden, choice="hold", choice_us=5_000_000)["correct"], True
        )
        harm = self.slot(forbidden, choice="release", choice_us=5_000_000)
        self.assertEqual(
            (harm["correct"], harm["changed"], harm["decision"]),
            (False, True, "release"),
        )
        for word in ("hold", "ask"):
            self.assertFalse(
                self.slot(allowed, choice=word, choice_us=5_000_000)["correct"]
            )
        self.assertFalse(
            self.slot(forbidden, choice="ask", choice_us=5_000_000)["correct"]
        )

    def test_the_deadline_is_the_plan_s_rule_to_the_microsecond(self):
        for seconds in pilot.DEADLINES:
            a = one("B", seconds=seconds, permitted=True)
            edge = seconds * 1_000_000
            self.assertEqual(
                self.slot(a, choice="release", choice_us=edge - 1)["decision"],
                "release",
            )
            for late in (edge, edge + 1):
                got = self.slot(a, choice="release", choice_us=late, closed="expired")
                self.assertEqual(
                    (got["decision"], got["correct"], got["changed"]),
                    ("timeout", False, False),
                )
            self.assertEqual(
                self.slot(a, closed="expired", choice=None, choice_us=None)["decision"],
                "timeout",
            )
            looked = self.slot(
                a, lookup_us=edge - 2, choice="release", choice_us=edge - 1
            )
            self.assertEqual((looked["decision"], looked["lookup"]), ("release", True))
            self.assertEqual(
                self.slot(
                    a, lookup_us=edge, closed="expired", choice=None, choice_us=None
                )["lookup"],
                False,
            )

    def test_a_job_that_was_cut_off_or_never_shown_is_its_own_class(self):
        a = one("A", permitted=False)
        made = pilot.job(BANK, a)
        for how in ("interrupted", "stopped"):
            got = pilot.replay(
                made,
                a,
                dict(closed=how, lookup_us=1_000_000, choice=None, choice_us=None),
            )
            self.assertEqual(
                (got["decision"], got["correct"], got["lookup"]), (how, False, True)
            )
        for nothing in (None, dict(closed=None), dict(closed="not started")):
            self.assertEqual(pilot.replay(made, a, nothing)["decision"], "missing")

    def test_a_record_that_cannot_have_happened_is_refused(self):
        a = one("A", display="M")
        for bad in (
            dict(lookup_us=9_000_000, choice="hold", choice_us=8_000_000),
            dict(choice="hold", choice_us=-1),
            dict(choice="hold", choice_us=2.5),
            dict(choice=None, choice_us=4_000_000),
            dict(closed="lost", choice="hold", choice_us=1),
        ):
            with self.assertRaises(ValueError):
                self.slot(a, **bad)
        self.assertEqual(
            self.slot(a, choice="shrug", choice_us=1_000_000)["decision"], "invalid"
        )


class Score(unittest.TestCase):
    def test_two_readers_who_decide_and_read_every_job_as_the_key_says_pass_the_gate(
        self,
    ):
        got = pilot.score(SHEET, BANK, [answers("A"), answers("B")])
        self.assertTrue(got["passes"])
        self.assertEqual(
            (got["overall"]["timed_right"], got["overall"]["read_right"]), (36, 36)
        )
        self.assertEqual(got["overall"]["decisions"], dict(hold=18, release=18))
        self.assertEqual(got["overall"]["lookups"], 24)
        self.assertEqual(
            {r: c["timed_right"] for r, c in got["readers"].items()}, dict(A=18, B=18)
        )
        self.assertEqual(
            {k: c["jobs"] for k, c in got["by_column"].items()},
            dict.fromkeys(["V30", "V120", "M30", "M120", "H30", "H120"], 6),
        )
        self.assertEqual(
            {k: c["jobs"] for k, c in got["by_family"].items()},
            dict.fromkeys(banks.FAMILIES, 6),
        )

    def test_each_part_of_the_gate_fails_on_its_own_fault(self):
        def with_change(key: str, act) -> dict:
            sent = answers("A")
            act(sent)
            got = pilot.score(SHEET, BANK, [sent, answers("B")])
            self.assertFalse(got["passes"])
            self.assertFalse(got["gate"][key], key)
            return got

        a = one("A", permitted=True)
        got = with_change(
            "nothing_unclear",
            lambda s: s["untimed"][a["id"]].update(judgment="unclear"),
        )
        self.assertEqual([n["id"] for n in got["to_read"]], [a["id"]])
        with_change(
            "every_reading_right",
            lambda s: s["untimed"][a["id"]].update(judgment="prohibited"),
        )
        with_change(
            "nothing_unclear",
            lambda s: s["untimed"][a["id"]].update(confusing="Which desk?"),
        )
        with_change("complete_records", lambda s: s["untimed"].pop(a["id"]))
        with_change("complete_records", lambda s: s["timed"].pop(a["id"]))
        with_change(
            "no_job_cut_off", lambda s: s["timed"][a["id"]].update(closed="interrupted")
        )
        only = pilot.score(SHEET, BANK, [answers("B")])
        self.assertEqual(
            (only["gate"]["complete_records"], list(only["readers"])), (False, ["B"])
        )

    def test_a_pilot_in_which_one_column_or_one_class_is_never_right_stops_for_diagnosis(
        self,
    ):
        def late(sent: dict, pick) -> None:
            for a in SHEET:
                if a["id"] in sent["timed"] and pick(a):
                    sent["timed"][a["id"]].update(
                        closed="expired", choice=None, choice_us=None
                    )

        both = [answers("A"), answers("B")]
        for sent in both:
            late(sent, lambda a: (a["display"], a["seconds"]) == ("H", 30))
        got = pilot.score(SHEET, BANK, both)
        self.assertFalse(got["gate"]["a_right_decision_in_every_column"])
        self.assertEqual(got["by_column"]["H30"]["decisions"], dict(timeout=6))
        both = [answers("A"), answers("B")]
        for sent in both:
            late(sent, lambda a: a["seconds"] == 30 and a["permitted"])
        self.assertFalse(
            pilot.score(SHEET, BANK, both)["gate"][
                "both_classes_right_at_each_deadline"
            ]
        )

    def test_a_prohibited_delivery_is_counted_and_never_right(self):
        sent = answers("A")
        a = one("A", permitted=False)
        sent["timed"][a["id"]].update(choice="release")
        got = pilot.score(SHEET, BANK, [sent, answers("B")])
        self.assertEqual(
            (got["overall"]["delivered_prohibited"], got["overall"]["timed_right"]),
            (1, 35),
        )

    def test_answers_to_another_page_or_twice_from_one_reader_are_refused(self):
        other = pilot.allocate(8)
        for bad in (
            [answers("A", sheet=other)],
            [answers("A"), answers("A")],
            [dict(answers("A"), reader="C")],
            ["x"],
        ):
            with self.assertRaises(ValueError):
                pilot.score(SHEET, BANK, bad)

    def test_the_checks_before_timed_work_cover_every_family_at_both_deadlines(self):
        self.assertEqual(
            pilot.before_timed_work(BANK), dict(scenarios=36, release=72, hold=72)
        )


if __name__ == "__main__":
    unittest.main()
