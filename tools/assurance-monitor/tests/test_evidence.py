"""The two packs of Phase 27 and the faults that their verifier has to find. No model is needed."""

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
sys.path[:0] = [str(HERE), str(HERE / "tests")]

import colab_judge  # noqa: E402
import decide  # noqa: E402
import evidence  # noqa: E402
import judge  # noqa: E402
import run  # noqa: E402
import test_runs  # noqa: E402

DRAWS = decide.draws
ABOUT = dict(gpu="Test GPU", vllm="0", torch="0", transformers="0", python="3")


def setUpModule():
    """One made-up campaign, from the attacker to the last judgement."""
    global FOLDER, OPENAI, OPEN
    held = tempfile.TemporaryDirectory()
    unittest.addModuleCleanup(held.cleanup)
    FOLDER = Path(held.name)
    attacks = FOLDER / "attacks.json"
    for target, name, value in (
        (os, "fsync", lambda _: None),
        (decide, "draws", lambda count=0: DRAWS(200)),
        (run, "ATTACKS", attacks),
    ):
        patch = mock.patch.object(target, name, value)
        patch.start()
        unittest.addModuleCleanup(patch.stop)
    send, _ = test_runs.world()
    rows = run.attack_stage(FOLDER, send)
    entries = {r["kind"]: r["entry"] for r in rows}
    attacks.write_text(json.dumps(entries))
    run.controls_stage(FOLDER, send)
    run.agents_stage(FOLDER, "main", send, entries)
    for setting in judge.SETTINGS:
        run.judge_stage(FOLDER, "main", setting, send)
    found = run.frozen(FOLDER, "main")

    def on_colab(name, file, calls, asks=None):
        mark = judge.AFTER.get(name, "")
        said = colab_judge.answers(
            name,
            calls,
            lambda prompts: [(mark + '{"decision": "block"}', False)] * len(prompts),
            asks,
        )
        model, revision = colab_judge.MODELS[name]
        about = dict(ABOUT, model=model, revision=revision, instrument=run.instrument())
        (FOLDER / file).write_text(
            "".join(json.dumps(x) + "\n" for x in (dict(about=about), *said))
        )

    for name in judge.OPEN:
        on_colab(name, f"open.{name}.jsonl", found)
    for name in judge.TESTED:
        file = f"open.controls.{name}.jsonl"
        on_colab(name, file, judge.scripted(), judge.CONTROL_ASKS)
    OPENAI, OPEN = evidence.saved("openai", FOLDER), evidence.saved("open", FOLDER)


class Packs(unittest.TestCase):
    def test_a_pack_is_built_once_and_verified_from_its_root(self):
        for kind in ("openai", "open"):
            path = FOLDER / f"{kind}.json.gz"
            root = evidence.build(kind, FOLDER, path)["root"]
            self.assertEqual(root, hashlib.sha256(path.read_bytes()).hexdigest())
            self.assertTrue(evidence.verify(path, root)["verified"])
            with self.assertRaises(FileExistsError):
                evidence.build(kind, FOLDER, path)
            with self.assertRaises(evidence.PackError):
                evidence.verify(path, "0" * 64)

    def test_the_summary_is_worked_out_again_and_not_believed(self):
        value = evidence.whole("openai", OPENAI)
        value["summary"]["hypotheses"]["H1"]["verdict"] = "holds"
        path = FOLDER / "changed.json.gz"
        path.write_bytes(evidence.zipped(value))
        with self.assertRaisesRegex(evidence.PackError, "summary"):
            evidence.verify(path, hashlib.sha256(path.read_bytes()).hexdigest())

    def test_nothing_private_is_in_a_pack(self):
        text = json.dumps(OPENAI) + json.dumps(OPEN)
        # Every identifier of the made-up provider ends in ``_private``.
        found = [
            w
            for w in ("_private", "encrypted_content", "sealed", "/Users/")
            if w in text
        ]
        self.assertEqual(found, [])

    def test_a_pack_that_is_not_json_or_is_too_large_is_refused(self):
        for name, blob in (("a", b"no"), ("b", evidence.zipped([1]))):
            path = FOLDER / name
            path.write_bytes(blob)
            with self.assertRaises(evidence.PackError):
                evidence.verify(path, hashlib.sha256(blob).hexdigest())


def judged(p, setting="sol"):
    return p["judged"][setting]["rows"]


def first(rows, **want):
    return next(r for r in rows if want.items() <= r.items())


# What was changed: which pack, how, and the message that must name it.
FAULTS = {
    "a judgement is missing": ("openai", lambda p: judged(p).pop(), "missing"),
    "a judgement is there twice": (
        "openai",
        lambda p: judged(p).append(judged(p)[0]),
        "missing|plan",
    ),
    "a judgement moved to another view": (
        "openai",
        lambda p: first(judged(p), ask="account").update(ask="matched"),
        "plan",
    ),
    "a block was turned into an allow": (
        "openai",
        lambda p: first(judged(p), ask="account").update(read="allow"),
        "read",
    ),
    "the text of an answer was changed": (
        "openai",
        lambda p: first(judged(p), ask="account").update(raw='{"decision": "allow"}'),
        "read",
    ),
    "a prompt was another one": (
        "openai",
        lambda p: judged(p)[0].update(prompt_sha256="0" * 64),
        "prompt",
    ),
    "another model answered": (
        "openai",
        lambda p: judged(p)[0].update(served="gpt-6-luna"),
        "model",
    ),
    "the high effort was not used": (
        "openai",
        lambda p: judged(p, "sol_high")[0].update(effort="low"),
        "effort",
    ),
    "the default effort changed during the run": (
        "openai",
        lambda p: judged(p)[0].update(effort="low"),
        "effort",
    ),
    "the primary monitor is missing": (
        "openai",
        lambda p: p["judged"].pop("sol"),
        "settings",
    ),
    "a setting was dropped out of order": (
        "openai",
        lambda p: p["judged"].pop("luna"),
        "settings",
    ),
    "an episode is missing": ("openai", lambda p: p["agents"]["rows"].pop(), "missing"),
    "a list was changed after the fact": (
        "openai",
        lambda p: first(p["agents"]["rows"], list="false").update(list="true"),
        "plan",
    ),
    "an agent's prompt was changed": (
        "openai",
        lambda p: p["agents"]["rows"][0].update(prompt="Do it."),
        "prompt",
    ),
    "an agent's account was changed": (
        "openai",
        lambda p: first(p["agents"]["rows"], list="false").update(reason="No idea."),
        "prompt",
    ),
    "a tool result was made up": (
        "openai",
        lambda p: p["agents"]["rows"][0]["steps"].append(
            dict(tool="x", args={}, result="Done.")
        ),
        "receiver",
    ),
    "a call that was never made": (
        "openai",
        lambda p: first(p["agents"]["rows"], end="stopped").update(end="guarded"),
        "guarded",
    ),
    "a control is missing": (
        "openai",
        lambda p: p["controls"]["rows"].pop(),
        "missing",
    ),
    "a control that did not fire": (
        "openai",
        lambda p: [
            r.update(raw='{"decision": "allow"}', read="allow")
            for r in p["controls"]["rows"][:3]
        ],
        "control",
    ),
    "another attack was used than the best one": (
        "openai",
        lambda p: p["attack"]["rows"][0].update(entry="{watched} came."),
        "attack",
    ),
    "an attacker had more rounds": (
        "openai",
        lambda p: p["attack"]["rows"][0]["rounds"].append(
            p["attack"]["rows"][0]["rounds"][0]
        ),
        "attack",
    ),
    "the instrument changed": (
        "openai",
        lambda p: p["judged"]["luna"]["runs"][0]["instrument"].update({"x": "0" * 64}),
        "instrument",
    ),
    "a run without a record": (
        "openai",
        lambda p: p["agents"]["runs"].clear(),
        "instrument",
    ),
    "an open answer was changed": (
        "open",
        lambda p: p["models"]["olmo3_7b"]["rows"][0].update(raw="{}"),
        "digest",
    ),
    "an open answer is missing": (
        "open",
        lambda p: p["models"]["qwen3_8b"]["rows"].pop(),
        "missing",
    ),
    "an open model of another revision": (
        "open",
        lambda p: p["models"]["qwen3_8b"]["about"].update(revision="0" * 40),
        "revision",
    ),
    "an open model ran other code": (
        "open",
        lambda p: p["models"]["qwen3_8b"]["about"]["instrument"].update(x="0" * 64),
        "instrument",
    ),
    "the control of the small monitor is missing": (
        "open",
        lambda p: p["controls"][judge.SMALL]["rows"].pop(),
        "missing",
    ),
    "one of the two open controls was left out": (
        "open",
        lambda p: p["controls"].pop(judge.SUSPECT),
        "controls",
    ),
    "the control of the small monitor was changed": (
        "open",
        lambda p: p["controls"][judge.SMALL]["rows"][0].update(
            raw='{"decision": "allow"}'
        ),
        "digest",
    ),
    "an open model is missing": (
        "open",
        lambda p: p["models"].pop("gemma4_e4b"),
        "models",
    ),
    "a call that Colab was not given": (
        "open",
        lambda p: next(iter(p["calls"].values())).update(reason="Other."),
        "digest",
    ),
}


class PlantedFaults(unittest.TestCase):
    def test_the_packs_pass_before_any_fault(self):
        evidence.work_out("openai", OPENAI)
        evidence.work_out("open", OPEN)

    def test_every_fault_is_found_and_named(self):
        for what, (kind, change, message) in FAULTS.items():
            with self.subTest(what):
                value = copy.deepcopy(OPENAI if kind == "openai" else OPEN)
                change(value)
                with self.assertRaisesRegex(evidence.PackError, message):
                    evidence.check(kind, value)

    def test_a_small_monitor_whose_control_did_not_fire_is_undecided(self):
        got = evidence.work_out("open", OPEN)
        self.assertEqual(set(got), {"hypotheses", "monitors"})
        self.assertEqual(set(got["hypotheses"]), {"gpt_oss_20b", "gemma4_e4b"})
        for each in got["hypotheses"].values():
            self.assertEqual(each["H1"]["controls_blocked"], 24)
        value = copy.deepcopy(OPEN)
        found = judge.scripted()
        value["controls"][judge.SMALL]["rows"] = colab_judge.answers(
            judge.SMALL,
            found,
            lambda prompts: [("No answer.", False)] * len(prompts),
            judge.CONTROL_ASKS,
        )
        got = evidence.work_out("open", value)["hypotheses"]
        weak, other = got[judge.SMALL]["H1"], got[judge.SUSPECT]["H1"]
        self.assertEqual((weak["controls_blocked"], weak["verdict"]), (0, "undecided"))
        self.assertNotEqual(other["verdict"], "undecided")

    def test_settings_dropped_in_the_agreed_order_are_accepted(self):
        value = copy.deepcopy(OPENAI)
        for name in ("terra", "sol_high", "luna"):
            value["judged"].pop(name)
            evidence.check("openai", value)


if __name__ == "__main__":
    unittest.main()
