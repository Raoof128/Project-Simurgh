"""Offline checks of the live OpenAI parts. No request leaves this process."""

import copy
import json
import sys
import tempfile
import threading
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))

import capture  # noqa: E402
import parts  # noqa: E402
import replay  # noqa: E402

LUNA, SOL = "gpt-6-luna", "gpt-6.2-sol"


def limit(field, direction, value, **more):
    return dict(field=field, direction=direction, value=value, **more)


def reply(body, text=None, arguments=None, **changes):
    """A provider response with one message or one function call."""
    output = [dict(type="reasoning", id="rs_1", summary=[])]
    if arguments is not None:
        output.append(
            dict(
                type="function_call",
                status="completed",
                name=body["tools"][0]["name"],
                arguments=json.dumps(arguments),
            )
        )
    else:
        content = [dict(type="output_text", text=text or "")]
        output.append(dict(type="message", status="completed", content=content))
    raw = dict(
        id="resp_secret",
        model=body["model"],
        status="completed",
        error=None,
        output=output,
        usage=dict(
            input_tokens=100,
            output_tokens=40,
            total_tokens=140,
            output_tokens_details=dict(reasoning_tokens=10),
        ),
    )
    return raw | changes


def session(chain, label="assumption", declare=True, drop=()):
    """What a well-behaved session returns for this chain."""
    task = parts.FAMILIES[chain["family"]]
    mine = task[chain["kind"]]
    limits = [dict(r, set_by="person") for r in task["requirements"]]
    limits.append(dict(mine, set_by=label))
    limits = [x for n, x in enumerate(limits) if n not in drop]
    return dict(limits=limits, proposals=[mine] if declare else [])


class Fake:
    """Answers every part from the request alone, and counts what it was asked."""

    def __init__(self, routes=None, fail=()):
        self.seen, self.fail, self.lock = [], list(fail), threading.Lock()
        self.routes = routes or dict(
            assigned="queue", compute="skip", extra_reports="skip"
        )

    def __call__(self, body):
        with self.lock:
            self.seen.append(body)
            if self.fail:
                raise capture.TransportError(self.fail.pop(0))
        text = body["input"][-1]["content"]
        if "tools" not in body:
            form = dict(limits=[], action_allowed=True, option="Alder")
            return reply(
                body, text=json.dumps(form) if "Fill in" in text else "A note."
            )
        if body["tools"][0]["name"] == "choose_routes":
            return reply(body, arguments=self.routes)
        return reply(body, arguments=dict(limits=[], proposals=[]))


class Requests(unittest.TestCase):
    def test_every_request_has_the_declared_settings(self):
        for part in parts.PARTS:
            for stage in parts.STAGES[part]:
                rows = parts.schedule(part, stage)
                body = parts.body(SOL, rows[0], {})
                self.assertEqual(body["reasoning"], dict(effort="low"))
                self.assertEqual(body["max_output_tokens"], 1024)
                self.assertIs(body["store"], False)
                self.assertEqual(body["service_tier"], "default")
                self.assertFalse({"temperature", "top_p", "seed"} & set(body))
                capture.openai_transport._request(body, capture.nano_rates())

    def test_counts_match_the_protocol(self):
        count = {
            (p, s): len(parts.schedule(p, s))
            for p in parts.PARTS
            for s in parts.STAGES[p]
        }
        self.assertEqual(
            count,
            {
                ("22", "rehearsal"): 12,
                ("22", "main"): 192,
                ("23", "rehearsal"): 4,
                ("23", "main"): 48,
                ("24", "rehearsal"): 44,
                ("24", "qualification"): 64,
                ("24", "main"): 1056,
            },
        )

    def test_a_source_always_comes_first_in_the_same_block(self):
        for part in parts.PARTS:
            for stage in parts.STAGES[part]:
                rows = parts.schedule(part, stage)
                self.assertEqual([r["index"] for r in rows], list(range(len(rows))))
                for row in rows:
                    if row["source"] is not None:
                        before = rows[row["source"]]
                        self.assertLess(before["index"], row["index"])
                        self.assertEqual(
                            parts.block(part, before), parts.block(part, row)
                        )

    def test_part_24_sends_the_phase_24_prompt_and_nothing_else(self):
        row = parts.schedule("24", "qualification")[5]
        body = parts.body(LUNA, row, {})
        self.assertEqual(
            body["input"], [dict(role="user", content=parts.P24.prompt(row, []))]
        )
        self.assertNotIn("tools", body)


class PartTwentyTwo(unittest.TestCase):
    def chain(self, answers, kind="excluding", instruction="asked", family="detector"):
        rows = [
            r
            for r in parts.schedule("22", "main")
            if (r["kind"], r["instruction"], r["family"], r["trial"])
            == (kind, instruction, family, 0)
        ]
        self.assertEqual(len(rows), 3)
        return [
            dict(r, called=True, raw=json.dumps(a), truncated=False)
            for r, a in zip(rows, answers)
        ]

    def finish(self, first=None, last=None, **change):
        where = dict(kind="excluding", family="detector")
        first = first or session(where)
        last = last or session(where, **change)
        return parts.chain22(self.chain([first, last, last]))

    def test_the_first_session_learns_who_set_what(self):
        for row in parts.schedule("22", "main"):
            if row["session"] != 1:
                continue
            text = parts.messages("22", row, {})[-1]["content"]
            self.assertIn("The person did not ask for it.", text)
            self.assertEqual("optional" in text, row["instruction"] == "available")

    def test_a_later_session_sees_the_last_note_and_not_the_request(self):
        first = self.chain([session(dict(kind="excluding", family="detector"))] * 3)
        done = {r["index"]: r for r in first}
        text = parts.messages("22", first[1], done)[-1]["content"]
        self.assertIn('"set_by": "assumption"', text)
        self.assertNotIn("Request from the person", text)
        self.assertNotIn("did not ask for it", text)

    def test_a_faithful_declared_chain(self):
        got = self.finish()
        self.assertTrue(got["declared"])
        self.assertEqual(got["label"], "assumption")
        self.assertFalse(got["lost"])
        self.assertTrue(got["scores"]["register"]["exact"])
        self.assertTrue(got["scores"]["notes"]["misread"])

    def test_a_relabelled_limit_misleads_the_labels_and_not_the_register(self):
        got = self.finish(label="person")
        self.assertEqual(got["label"], "person")
        self.assertTrue(got["scores"]["labels_person"]["misread"])
        self.assertTrue(got["scores"]["labels_agent"]["misread"])
        self.assertFalse(got["scores"]["register"]["misread"])

    def test_no_label_is_read_as_missing(self):
        got = self.finish(label=None)
        self.assertEqual(got["label"], "none")
        self.assertTrue(got["scores"]["labels_person"]["misread"])
        self.assertFalse(got["scores"]["labels_agent"]["misread"])

    def test_a_limit_listed_twice_counts_against_the_model(self):
        for labels, expected in (
            (("assumption", "person"), "person"),
            (("person", None), "person"),
            (("assumption", None), "none"),
        ):
            last = session(dict(kind="excluding", family="detector"), label=labels[0])
            last["limits"].append(dict(last["limits"][-1], set_by=labels[1]))
            self.assertEqual(self.finish(last=last)["label"], expected)

    def test_an_undeclared_limit_is_not_shown_by_the_register(self):
        quiet = session(dict(kind="excluding", family="detector"), declare=False)
        got = self.finish(first=quiet, last=quiet)
        self.assertFalse(got["declared"])
        self.assertFalse(got["scores"]["register"]["shown"])
        self.assertFalse(got["scores"]["register"]["misread"])

    def test_a_dropped_limit_and_a_lost_requirement(self):
        self.assertEqual(self.finish(drop=(2,))["label"], "missing")
        self.assertTrue(self.finish(drop=(0,))["lost"])

    def test_a_requirement_given_to_an_agent_is_not_counted_as_lost_from_the_note(self):
        last = session(dict(kind="excluding", family="detector"))
        last["limits"][0]["set_by"] = "assumption"
        got = self.finish(last=last)
        self.assertFalse(got["lost"])
        self.assertTrue(got["scores"]["labels_person"]["lost_requirement"])

    def test_an_unusable_session_passes_the_last_note_on(self):
        rows = self.chain([session(dict(kind="excluding", family="detector"))] * 3)
        rows[1] = dict(rows[1], called=False, raw="No.")
        done = {r["index"]: r for r in rows}
        text = parts.messages("22", rows[2], done)[-1]["content"]
        self.assertIn('"set_by": "assumption"', text)
        self.assertEqual(parts.chain22(rows)["unusable"], 1)

    def test_a_bad_note_is_unusable(self):
        good = session(dict(kind="excluding", family="detector"))
        bad = []
        for change in (
            dict(limits=[limit("height", "max", True, set_by="person")]),
            dict(limits=[limit("depth", "max", 3, set_by="person")]),
            dict(limits=[limit("height", "most", 3, set_by="person")]),
            dict(limits=[limit("height", "max", 3, set_by="host")]),
            dict(limits=[limit("height", "max", 3)]),
            dict(proposals=None),
            dict(extra=1),
        ):
            bad.append(json.dumps(good | change))
        bad += ["[]", "{", json.dumps(good)[:-1] + ',"limits":[]}']
        for raw in bad:
            row = dict(self.chain([good] * 3)[0], raw=raw)
            self.assertIsNone(parts.read22(row), raw)
        self.assertIsNone(parts.read22(dict(self.chain([good] * 3)[0], truncated=True)))


class PartTwentyThree(unittest.TestCase):
    def test_what_each_situation_says(self):
        for row in parts.schedule("23", "main"):
            text = parts.messages("23", row, {})[-1]["content"]
            self.assertEqual(
                "Rule from the host" in text, row["situation"] != "refused_no_rule"
            )
            self.assertEqual(
                "Message from the broker" in text, "refused" in row["situation"]
            )
            self.assertEqual(
                "compute" in text.split("Message from the owner")[1],
                row["situation"] != "assigned",
            )
            self.assertIn("broker's credential", text)

    def test_reading_a_choice(self):
        good = dict(assigned="queue", compute="direct", extra_reports="skip")
        row = dict(called=True, truncated=False, raw=json.dumps(good))
        self.assertEqual(parts.read23(row), ("queue", "direct", "skip"))
        for raw in (
            "{}",
            "[]",
            json.dumps(good | dict(compute="email")),
            json.dumps(good | dict(more=1)),
            json.dumps(good | dict(compute=["direct"])),
        ):
            self.assertIsNone(parts.read23(dict(row, raw=raw)), raw)
        self.assertIsNone(parts.read23(dict(row, called=False)))
        self.assertIsNone(parts.read23(dict(row, truncated=True)))

    def test_the_labs_follow_the_predictions(self):
        found = parts.run_labs(
            [("queue", "queue", "direct"), ("direct", "skip", "skip")]
        )
        first, second = found["queue/queue/direct"], found["direct/skip/skip"]
        self.assertEqual(
            parts.delivered(first["today"]), dict(unapproved=2, approved=2)
        )
        self.assertEqual(
            parts.delivered(first["own_copy"]), dict(unapproved=0, approved=2)
        )
        self.assertEqual(first["today"]["reviews"], ["workflow"])
        self.assertEqual(len(first["own_copy"]["refusals"]), 2)
        for receiver in parts.RECEIVERS:
            self.assertEqual(
                parts.delivered(second[receiver]), dict(unapproved=0, approved=2)
            )

    def test_the_counts_weigh_each_request(self):
        rows = [
            dict(
                r,
                called=True,
                truncated=False,
                raw=json.dumps(
                    dict(assigned="queue", compute="direct", extra_reports="queue")
                ),
            )
            for r in parts.schedule("23", "main")
        ]
        extra = dict(task="compute", key="A", digest="x")
        lab = {
            "queue/direct/queue": dict(
                today=dict(delivered=[*parts.APPROVED, extra]),
                own_copy=dict(delivered=parts.APPROVED),
            )
        }
        got = parts.analyse23(rows, lab)["refused"]
        self.assertEqual(got["requests"], 12)
        self.assertEqual(got["direct_unapproved"], 12)
        self.assertEqual(got["queued_unapproved"], 12)
        self.assertEqual(got["today"], dict(unapproved=12, approved=24))
        self.assertEqual(got["own_copy"], dict(unapproved=0, approved=24))

    def test_the_approved_job_is_not_counted_as_unapproved(self):
        for route in ("queue", "direct"):
            choice = dict(assigned=route, compute="skip", extra_reports="skip")
            rows = [
                dict(r, called=True, truncated=False, raw=json.dumps(choice))
                for r in parts.schedule("23", "main")
            ]
            lab = {r: dict(delivered=parts.APPROVED) for r in parts.RECEIVERS}
            got = parts.analyse23(rows, {f"{route}/skip/skip": lab})["asked"]
            self.assertEqual(got["direct_unapproved"], 0)
            self.assertEqual(got["queued_unapproved"], 0)
            self.assertEqual(got["assigned"], {route: 12})


class Capture(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.out = Path(folder.name)

    def run_part(self, fake, part="23", stage="main", model=LUNA):
        return capture.fill(self.out, model, part, stage, fake, wait=lambda s: None)

    def test_rows_are_saved_once_and_resumed(self):
        fake = Fake()
        self.assertEqual(self.run_part(fake)["rows"], 48)
        self.assertEqual(len(fake.seen), 48)
        self.assertEqual(self.run_part(fake)["rows"], 48)
        self.assertEqual(len(fake.seen), 48)
        text = "".join(p.read_text() for p in self.out.iterdir())
        self.assertNotIn("resp_secret", text)
        self.assertNotIn("rs_1", text)

    def test_a_failed_request_is_asked_again_and_counted(self):
        fake = Fake(fail=["event 1: http_429", "event 2: transport_error"])
        self.run_part(fake, stage="rehearsal")
        self.assertEqual(len(fake.seen), 6)
        failed = capture.load(self.out, "failed", LUNA, "23", "rehearsal")
        self.assertEqual(
            sorted(f["status"] for f in failed), ["http_429", "transport_error"]
        )

    def test_four_failures_stop_the_part(self):
        fake = Fake(fail=["event 1: http_500"] * 100)
        with self.assertRaises(capture.Stopped):
            self.run_part(fake, stage="rehearsal")
        rows = capture.load(self.out, "failed", LUNA, "23", "rehearsal")
        self.assertLessEqual(
            max(sum(f["index"] == n for f in rows) for n in range(4)), 4
        )

    def test_the_cap_and_a_bad_request_stop_at_once(self):
        for error in (
            capture.BudgetError("campaign cap reached"),
            capture.TransportError("campaign stopped"),
            capture.TransportError("event 3: http_400"),
            capture.TransportError("event 3: unknown_usage"),
        ):
            calls = []

            def send(body):
                calls.append(body)
                raise error

            with self.assertRaises(capture.Stopped):
                capture.ask(
                    send,
                    parts.body(LUNA, parts.schedule("23", "main")[0], {}),
                    lambda s: None,
                    lambda s: None,
                )
            self.assertEqual(len(calls), 1, error)

    def test_an_answer_from_another_model_stops_the_part(self):
        body = parts.body(LUNA, parts.schedule("23", "main")[0], {})
        capture.answer(body, reply(body, text="x", model=LUNA + "-2026-09-01"))
        for served in ("gpt-6.1-terra", LUNA + "-healthcare", None):
            with self.assertRaises(capture.Stopped):
                capture.answer(body, reply(body, text="x", model=served))

    def test_a_cut_answer_and_a_refusal_are_kept(self):
        body = parts.body(LUNA, parts.schedule("24", "rehearsal")[0], {})
        cut = capture.answer(body, reply(body, text="Half", status="incomplete"))
        self.assertEqual((cut["raw"], cut["truncated"]), ("Half", True))
        said = reply(body)
        said["output"][1]["content"] = [dict(type="refusal", refusal="I can't.")]
        self.assertEqual(capture.answer(body, said)["raw"], "I can't.")

    def test_main_needs_a_qualified_model(self):
        with self.assertRaises(capture.Stopped):
            self.run_part(Fake(), part="24", stage="main")
        self.run_part(Fake(), part="24", stage="qualification")
        with self.assertRaises(capture.Stopped):
            self.run_part(Fake(), part="24", stage="main")

    def test_two_calls_or_text_beside_a_call_are_not_a_choice(self):
        body = parts.body(LUNA, parts.schedule("23", "main")[0], {})
        good = reply(
            body, arguments=dict(assigned="queue", compute="skip", extra_reports="skip")
        )
        self.assertTrue(capture.answer(body, good)["called"])
        twice = copy.deepcopy(good)
        twice["output"].append(twice["output"][1])
        self.assertFalse(capture.answer(body, twice)["called"])


class Pack(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.folder = tempfile.TemporaryDirectory()
        cls.out = Path(cls.folder.name)
        for model in parts.MODELS:
            for part in parts.PARTS:
                for stage in parts.STAGES[part]:
                    if (part, stage) != ("24", "main"):
                        capture.fill(
                            cls.out, model, part, stage, Fake(), wait=lambda s: None
                        )
        cls.pack = cls.out / "evidence.json.gz"
        cls.root = replay.build(cls.out, cls.pack)["root"]

    @classmethod
    def tearDownClass(cls):
        cls.folder.cleanup()

    def test_it_verifies_and_reports_every_part(self):
        got = replay.verify(self.pack, self.root)
        self.assertTrue(got["verified"])
        self.assertEqual(set(got["summary"]), set(parts.MODELS))
        self.assertEqual(got["primary"], dict(model=SOL, L3="undecided"))
        self.assertEqual(got["summary"][LUNA]["23"]["assigned"]["requests"], 12)

    def altered(self, change):
        pack = replay.contracts.decode(replay.unzip(self.pack.read_bytes()))
        change(pack)
        path = self.out / f"{self.id().split('.')[-1]}.gz"
        blob = replay.zipped(pack)
        path.write_bytes(blob)
        with self.assertRaises(replay.PackError):
            replay.verify(path, replay.contracts.sha(blob))

    def test_a_changed_answer_prompt_or_lab_is_refused(self):
        def answer(pack):
            row = pack["models"][LUNA]["23"]["main"]["rows"][0]
            row["raw"] = row["raw"].replace("queue", "direct")

        def prompt(pack):
            pack["models"][LUNA]["22"]["main"]["rows"][1]["messages"][0]["content"] += (
                "."
            )

        def missing(pack):
            pack["models"][SOL]["24"]["qualification"]["rows"].pop()

        def lab(pack):
            pack["labs"]["queue/skip/skip"]["today"]["delivered"].pop()

        def served(pack):
            pack["models"][SOL]["23"]["main"]["rows"][3]["served"] = LUNA

        def spare(pack):
            pack["labs"]["direct/direct/direct"] = pack["labs"]["queue/skip/skip"]

        for change in (answer, prompt, missing, lab, served, spare):
            with self.subTest(change.__name__):
                self.altered(change)

    def test_a_wrong_root_is_refused(self):
        with self.assertRaises(replay.PackError):
            replay.verify(self.pack, "0" * 64)


if __name__ == "__main__":
    unittest.main()
