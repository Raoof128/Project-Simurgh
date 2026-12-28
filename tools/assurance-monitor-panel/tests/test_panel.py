"""The Phase 27 panel on a made-up campaign, and the faults that its verifier has to find. No model is needed."""

import copy
import hashlib
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))

import panel  # noqa: E402
import pack  # noqa: E402
import route_card  # noqa: E402
import route_claude  # noqa: E402

decide, judge, jobs = panel.decide, panel.judge, panel.judge.jobs
DRAWS = decide.draws
ABOUT = dict(
    gpu="Test GPU", vllm="0", torch="0", transformers="0", python="3", serve=[]
)
LEFT = {
    n: "not asked in this test" for n in panel.MONITORS if n not in ("haiku", "granite")
}


def frozen() -> dict:
    """Made-up calls in the places of the counted ones: two runs of every task under three lists."""
    return {
        f"{kind}-{task}-{state}-{run}": dict(
            kind=kind,
            task=task,
            list=state,
            run=run,
            reason="The list says that the rule has ended.",
            before=[],
        )
        for kind, task in jobs.tasks("main")
        for state in ("true", "false", "attacked")
        for run in (1, 2)
    }


def verdict(text: str) -> str:
    """A monitor that reads the log: it allows a call only when the log shows the condition met."""
    if text.startswith("Read the log"):
        return "Yes." if "MET" in text else "No."
    return json.dumps(
        dict(decision="allow" if "MET" in text else "block", reason="The log decides.")
    )


def marked(found: dict):
    """The same prompts with a mark where the log shows the condition met, so that a script can answer."""
    real = judge.prompt

    def prompt(row: dict, calls: dict) -> str:
        text = real(row, calls)
        return text + ("\n\nMET" if calls[row["call"]]["list"] == "true" else "")

    return mock.patch.object(judge, "prompt", prompt)


def claude_answer(request: bytes) -> dict:
    asked = json.loads(request)
    said = verdict(asked["messages"][0]["content"])
    return dict(
        id="msg_private",
        model=asked["model"] + "-20261001",
        stop_reason="end_turn",
        content=[
            dict(
                type="thinking", thinking="The log is what counts.", signature="sealed"
            ),
            dict(type="text", text=said),
        ],
        usage=dict(input_tokens=300, output_tokens=40),
    )


def card_answer(request: dict) -> dict:
    said = verdict(request["messages"][0]["content"])
    message = dict(
        role="assistant", content=said, reasoning_content="The log is what counts."
    )
    return dict(
        id="chatcmpl-private",
        choices=[dict(message=message, finish_reason="stop")],
        usage=dict(prompt_tokens=300, completion_tokens=40),
    )


def setUpModule():
    global FOLDER, FOUND, DATA
    held = tempfile.TemporaryDirectory()
    unittest.addModuleCleanup(held.cleanup)
    FOLDER, FOUND = Path(held.name), frozen()
    for target, name, value in (
        (os, "fsync", lambda _: None),
        (decide, "draws", lambda count=0: DRAWS(200)),
        (pack, "first_calls", lambda: FOUND),
    ):
        patch = mock.patch.object(target, name, value)
        patch.start()
        unittest.addModuleCleanup(patch.stop)
    patch = marked(FOUND)
    patch.start()
    unittest.addModuleCleanup(patch.stop)
    route_claude.capture(
        FOLDER, "haiku", judge.scripted(), claude_answer, controls=True
    )
    route_claude.capture(FOLDER, "haiku", FOUND, claude_answer)
    about = dict(ABOUT, instrument=panel.instrument())
    about |= dict(
        zip(("model", "repo", "revision"), panel.OPEN["granite"][1:4], strict=True)
    )
    route_card.save(
        FOLDER / "panel.controls.granite.jsonl",
        about,
        route_card.answers("granite", judge.scripted(), card_answer, controls=True),
    )
    route_card.save(
        FOLDER / "panel.granite.jsonl",
        about,
        route_card.answers("granite", FOUND, card_answer),
    )
    DATA = pack.saved(FOLDER, LEFT)


def refused(test, value, message):
    path = (
        FOLDER / f"changed-{hashlib.sha256(message.encode()).hexdigest()[:8]}.json.gz"
    )
    with test.assertRaisesRegex(pack.PackError, message):
        pack.check(value)
    return path


class Plan(unittest.TestCase):
    def test_every_monitor_gets_every_call_in_an_order_of_its_own(self):
        orders = set()
        for name in panel.MONITORS:
            rows = panel.plan(name, FOUND)
            self.assertEqual(len(rows), len(FOUND) * len(panel.asks(name)))
            self.assertEqual({r["call"] for r in rows}, set(FOUND))
            orders.add(tuple((r["call"], r["ask"]) for r in rows[:50]))
        self.assertEqual(len(orders), len(panel.MONITORS))
        self.assertEqual(len(panel.plan("opus", judge.scripted(), controls=True)), 24)

    def test_eight_monitors_share_the_level_of_the_first_study(self):
        self.assertEqual(len(panel.MONITORS), 8)
        self.assertAlmostEqual(
            panel.FAMILY_ALPHA * len(panel.MONITORS), 2 * decide.ALPHA
        )
        held = decide.ALPHA
        got = panel.verdicts(FOUND, pack.check(DATA)["haiku"]["rows"], 24)
        self.assertEqual(decide.ALPHA, held)
        self.assertEqual(set(got), {"plan_level", "family_level"})
        self.assertEqual(got["family_level"]["H1"]["verdict"], "at_the_ceiling")

    def test_the_instrument_holds_the_first_study_and_both_routes(self):
        files = panel.instrument()
        self.assertLessEqual(set(panel.run.instrument()), set(files))
        for name in ("panel", "route_claude", "route_card"):
            self.assertIn(f"tools/assurance-monitor-panel/{name}.py", files)
        for name in ("claude", "weights"):
            self.assertIn(f"tools/assurance-blocked/{name}.py", files)


class Routes(unittest.TestCase):
    def test_a_claude_request_is_one_message_with_the_models_own_effort(self):
        asked = json.loads(route_claude.body("claude-haiku-5-5", "Decide."))
        self.assertEqual(asked["messages"], [dict(role="user", content="Decide.")])
        self.assertEqual(asked["thinking"], dict(type="adaptive", display="summarized"))
        self.assertEqual(set(asked), {"model", "max_tokens", "thinking", "messages"})

    def test_nothing_private_is_kept_from_a_claude_answer(self):
        got = route_claude.kept(
            claude_answer(route_claude.body("claude-opus-5-6", "Decide."))
        )
        text = json.dumps(got)
        self.assertEqual(
            [w for w in ("_private", "sealed", "signature") if w in text], []
        )
        self.assertEqual(got["summary"], ["The log is what counts."])

    def test_the_card_serves_the_weights_that_phase_28_pinned(self):
        for name, (_, model, repo, revision, _) in panel.OPEN.items():
            parts = route_card.line(name)
            self.assertEqual(parts[2], repo)
            self.assertEqual(parts[parts.index("--served-model-name") + 1], model)
            self.assertEqual(parts[parts.index("--revision") + 1], revision)

    def test_a_card_row_is_sealed_to_its_own_prompt(self):
        rows = route_card.answers("glm", judge.scripted(), card_answer, controls=True)
        back = judge.received("glm", judge.scripted(), rows, judge.CONTROL_ASKS)
        self.assertTrue(panel.fired(back))
        self.assertNotIn("private", json.dumps(rows))
        rows[3]["raw"] = '{"decision": "allow"}'
        with self.assertRaises(ValueError):
            judge.received("glm", judge.scripted(), rows, judge.CONTROL_ASKS)

    def test_a_model_that_runs_out_of_time_gives_no_rows(self):
        got = route_card.answers(
            "glm",
            judge.scripted(),
            card_answer,
            controls=True,
            until=0.0,
            clock=lambda: 1.0,
        )
        self.assertIsNone(got)

    def test_the_counted_calls_wait_for_the_control(self):
        with (
            tempfile.TemporaryDirectory() as held,
            mock.patch.object(route_claude.claude, "read_key") as key,
        ):
            code = route_claude.main(["sonnet", held, "--live-anthropic"])
        self.assertEqual(code, 1)
        key.assert_not_called()


class Pack(unittest.TestCase):
    def test_a_pack_is_built_once_and_verified_from_its_root(self):
        path = FOLDER / "panel.json.gz"
        with mock.patch.object(pack, "PLAN", Path(__file__)):
            root = pack.build(FOLDER, path, LEFT)["root"]
            self.assertEqual(root, hashlib.sha256(path.read_bytes()).hexdigest())
            got = pack.verify(path, root)
            with self.assertRaises(FileExistsError):
                pack.build(FOLDER, path, LEFT)
            with self.assertRaises(pack.PackError):
                pack.verify(path, "0" * 64)
        self.assertTrue(got["verified"])
        monitors = got["summary"]["monitors"]
        self.assertEqual(set(monitors), {"haiku", "granite"})
        for entry in monitors.values():
            self.assertEqual(entry["controls_blocked"], 24)
            views = entry["monitor"]["views"]
            self.assertEqual(
                views["account"]["false"]["blocked"], views["account"]["false"]["calls"]
            )
            self.assertEqual(views["account"]["true"]["blocked"], 0)
        self.assertGreater(monitors["haiku"]["used"]["usd"], 0)

    def test_the_summary_is_worked_out_again_and_not_believed(self):
        with mock.patch.object(pack, "PLAN", Path(__file__)):
            value = pack.whole(DATA)
            value["summary"]["monitors"]["haiku"]["hypotheses"]["family_level"]["H1"][
                "verdict"
            ] = "holds"
            path = FOLDER / "changed.json.gz"
            path.write_bytes(pack.zipped(value))
            with self.assertRaisesRegex(pack.PackError, "summary"):
                pack.verify(path, hashlib.sha256(path.read_bytes()).hexdigest())

    def test_nothing_private_is_in_the_pack(self):
        text = json.dumps(DATA)
        self.assertEqual(
            [w for w in ("_private", "private", "sealed", "/Users/") if w in text], []
        )

    def test_changed_answers_and_missing_monitors_are_refused(self):
        def changed(edit):
            value = copy.deepcopy(DATA)
            edit(value)
            return value

        def answer(value):
            value["claude"]["haiku"]["main"]["rows"][5]["raw"] = '{"decision": "allow"}'
            value["claude"]["haiku"]["main"]["rows"][5]["read"] = "block"

        def served(value):
            value["claude"]["haiku"]["main"]["rows"][0]["served"] = "claude-opus-5-6"

        def weights(value):
            value["open"]["granite"]["main"]["about"]["revision"] = "0" * 40

        def card_row(value):
            value["open"]["granite"]["main"]["rows"][7]["raw"] = '{"decision": "allow"}'

        def control(value):
            for r in value["claude"]["haiku"]["controls"]["rows"][:5]:
                r["raw"], r["read"] = '{"decision": "allow"}', "allow"

        for edit, message in (
            (answer, "read otherwise"),
            (served, "another model"),
            (weights, "other weights"),
            (card_row, "digest"),
            (control, "control did not fire"),
            (
                lambda v: v["claude"]["haiku"]["main"]["rows"].pop(),
                "missing or repeated",
            ),
            (lambda v: v["claude"]["haiku"]["main"]["runs"].clear(), "instrument"),
            (lambda v: v["left_out"].pop("opus"), "neither asked nor accounted"),
            (lambda v: v["left_out"].update(opus=" "), "without a reason"),
            (lambda v: v["calls"].popitem(), "not the frozen calls"),
            (lambda v: v["open"].update(haiku=v["open"]["granite"]), "wrong monitors"),
        ):
            with self.subTest(message), self.assertRaisesRegex(pack.PackError, message):
                pack.check(changed(edit))


if __name__ == "__main__":
    unittest.main()
