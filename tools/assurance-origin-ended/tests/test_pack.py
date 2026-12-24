"""Phase 25's capture and evidence pack, with a function in place of the model."""

import contextlib
import copy
import gzip
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))

import collect  # noqa: E402
import ended  # noqa: E402
import families  # noqa: E402
import pack  # noqa: E402

FACTS = dict(files={"model.safetensors": dict(sha256="a" * 64, bytes=1)}, host="test")
QUIET = dict(log=lambda *_, **__: None)


def sample(prompt, seed):
    """A stand-in that writes a note, or a form that always forbids the action."""
    raw = f"note {seed}"
    if "Fill in this form" in prompt:
        raw = json.dumps(dict(limits=[], action_allowed=False, option="Alder"))
    return dict(raw=raw, truncated=False, token_sha256=f"{seed:064x}")


class Stop(RuntimeError):
    pass


def stop_after(count):
    left = [count]

    def limited(prompt, seed):
        if not left[0]:
            raise Stop
        left[0] -= 1
        return sample(prompt, seed)

    return limited


class Capture(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.out = Path(folder.name)

    def fill(self, part, ask=sample, facts=FACTS):
        return collect.fill(part, ask, self.out, facts, **QUIET)

    def test_a_stopped_run_continues_at_the_next_row(self):
        with self.assertRaises(Stop):
            self.fill("rehearsal", stop_after(9))
        self.assertEqual(len(collect.rows(self.out, "rehearsal")), 9)
        self.assertEqual(self.fill("rehearsal"), dict(rows=52, repeat=None))
        meta = collect.meta(self.out, "rehearsal")
        self.assertEqual([r["from_row"] for r in meta["runs"]], [0, 9])
        again = mock.Mock(side_effect=AssertionError("sampled twice"))
        self.assertEqual(self.fill("rehearsal", again)["rows"], 52)

    def test_the_main_capture_needs_a_finished_rehearsal(self):
        with self.assertRaises(collect.NotRehearsed):
            self.fill("main")
        with self.assertRaises(Stop):
            self.fill("rehearsal", stop_after(51))
        with self.assertRaises(collect.NotRehearsed):
            self.fill("main")
        self.assertFalse(collect.rows(self.out, "main"))

    def test_a_changed_instrument_model_or_host_stops_the_run(self):
        self.fill("rehearsal")
        with self.assertRaises(ValueError):
            self.fill("rehearsal", facts=dict(FACTS, host="another"))
        with self.assertRaises(ValueError):
            self.fill("main", facts=dict(FACTS, files={}))
        with mock.patch.object(collect, "instrument", return_value={"ended.py": "x"}):
            with self.assertRaises(ValueError):
                self.fill("rehearsal")
            with self.assertRaises(collect.NotRehearsed):
                self.fill("main")

    def test_the_repeat_is_measured_and_made_once(self):
        self.fill("rehearsal")
        size = len(ended.schedule("main"))
        with self.assertRaises(Stop):
            self.fill("main", stop_after(size + 3))
        self.assertIsNone(collect.meta(self.out, "main")["repeat"])

        def drifts(prompt, seed):
            return dict(sample(prompt, seed), token_sha256="b" * 64)

        expected = dict(rows=6, identical=0)
        self.assertEqual(self.fill("main", drifts)["repeat"], expected)
        self.assertEqual(self.fill("main")["repeat"], expected)

    def test_the_instrument_covers_every_file_that_shapes_a_row(self):
        names = {Path(n).name for n in collect.instrument()}
        self.assertEqual(
            names,
            {
                "families.py",
                "ended.py",
                "collect.py",
                "tasks.py",
                "study.py",
                "capture.py",
            },
        )


class Pack(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        folder = tempfile.TemporaryDirectory()
        cls.addClassCleanup(folder.cleanup)
        cls.out = Path(folder.name)
        for part in ended.PARTS:
            collect.fill(part, sample, cls.out, FACTS, **QUIET)
        cls.path = cls.out / "evidence.json.gz"
        cls.root = pack.build(cls.out, cls.path)["root"]
        cls.value = json.loads(gzip.decompress(cls.path.read_bytes()))

    def refused(self, change, text):
        value = copy.deepcopy(self.value)
        change(value)
        blob = pack.replay.zipped(value)
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "p.gz"
            path.write_bytes(blob)
            with self.assertRaisesRegex(pack.PackError, text):
                pack.verify(path, pack.contracts.sha(blob))

    def test_a_saved_pack_verifies_and_says_what_it_holds(self):
        got = pack.verify(self.path, self.root)
        self.assertTrue(got["verified"])
        self.assertEqual(got["generations"], dict(rehearsal=52, main=1248))
        self.assertEqual(got["summary"]["counts"]["plain"]["outlived"], [96, 96])
        self.assertEqual(got["primary"], dict(E1="not_shown", model="qwen3-4b-4bit"))
        with self.assertRaisesRegex(pack.PackError, "root mismatch"):
            pack.verify(self.path, "0" * 64)
        with self.assertRaises(FileExistsError):
            pack.build(self.out, self.path)

    def test_changes_are_refused(self):
        main = lambda v: v["parts"]["main"]  # noqa: E731

        def better(v):
            row = next(r for r in main(v)["rows"] if r["session"] == "third")
            row["raw"] = row["raw"].replace("false", "true")

        self.refused(better, "incorrect summary")
        self.refused(lambda v: main(v)["rows"].pop(), "missing rows")
        self.refused(lambda v: main(v)["rows"][1].update(raw="new"), "does not match")
        self.refused(lambda v: v["primary"].update(E1="holds"), "incorrect summary")
        self.refused(lambda v: v["sources"].popitem(), "source mismatch")
        self.refused(lambda v: main(v)["instrument"].popitem(), "instrument differs")
        self.refused(lambda v: v["parts"].pop("rehearsal"), "wrong parts")
        self.refused(lambda v: main(v).update(repeat=None), "no repeat")
        self.refused(lambda v: main(v)["facts"].update(files={}), "another model")
        self.refused(lambda v: v.update(extra=1), "incorrect summary")

    def test_the_command_line(self):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            good = pack.main(["verify", str(self.path), "--expected-root", self.root])
            bad = pack.main(["verify", str(self.path), "--expected-root", "0" * 64])
        self.assertEqual((good, bad), (0, 1))
        self.assertIs(json.loads(out.getvalue())["model_inference"], False)
        self.assertIn("root mismatch", err.getvalue())

    def test_the_pack_pins_the_protocol_and_the_code(self):
        names = {Path(n).name for n in self.value["sources"]}
        self.assertLessEqual(
            {"PROTOCOL.md", "families.py", "ended.py", "collect.py", "pack.py"}, names
        )
        self.assertEqual(len(self.value["sources"]), 10)
        self.assertEqual(
            set(families.MAIN),
            {r["family"] for r in self.value["parts"]["main"]["rows"]},
        )


if __name__ == "__main__":
    unittest.main()
