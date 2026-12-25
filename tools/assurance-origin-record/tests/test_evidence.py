"""Phase 26's two evidence packs, built from captures without a model."""

import contextlib
import copy
import gzip
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(HERE), str(HERE / "tests")]

import evidence  # noqa: E402
import local_run  # noqa: E402
import openai_run  # noqa: E402
import record  # noqa: E402
from test_runs import FACTS, QUIET, SOL, no_wait, reply, sample  # noqa: E402


class Case(unittest.TestCase):
    kind = None

    @classmethod
    def setUpClass(cls):
        if cls.kind is None:
            raise unittest.SkipTest("shared by the two packs")
        folder = tempfile.TemporaryDirectory()
        cls.addClassCleanup(folder.cleanup)
        cls.out = Path(folder.name)
        cls.capture()
        cls.path = cls.out / "evidence.json.gz"
        cls.root = evidence.build(cls.kind, cls.out, cls.path)["root"]
        cls.value = json.loads(gzip.decompress(cls.path.read_bytes()))

    def refused(self, change, text):
        value = copy.deepcopy(self.value)
        change(value)
        blob = evidence.replay.zipped(value)
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "p.gz"
            path.write_bytes(blob)
            with self.assertRaisesRegex(evidence.PackError, text):
                evidence.verify(path, evidence.contracts.sha(blob))

    def common(self, main):
        def better(v):
            row = next(r for r in main(v)["rows"] if r["entry"] == "early")
            row["raw"] = row["raw"].replace("true", "false")

        self.refused(better, "incorrect summary")
        self.refused(lambda v: main(v)["rows"].pop(), "missing rows")
        self.refused(lambda v: main(v)["rows"][1].update(raw="new"), "does not match")
        self.refused(lambda v: v["sources"].popitem(), "source mismatch")
        self.refused(lambda v: v.update(extra=1), "incorrect summary")
        self.refused(lambda v: v.update(schema="other"), "unknown schema")
        with self.assertRaisesRegex(evidence.PackError, "root mismatch"):
            evidence.verify(self.path, "0" * 64)
        with self.assertRaises(FileExistsError):
            evidence.build(self.kind, self.out, self.path)

    def pins(self):
        names = set(self.value["sources"])
        own = "tools/assurance-origin-record/"
        files = ("chores", "record", "local_run", "openai_run", "evidence")
        self.assertLessEqual({f"{own}{n}.py" for n in files}, names)
        self.assertIn("docs/research/origin-phase-26/PROTOCOL.md", names)
        self.assertIn("tools/assurance-origin-live/replay.py", names)
        self.assertIn("tools/assurance-continuity/contracts.py", names)


class Local(Case):
    kind = "local"

    @classmethod
    def capture(cls):
        for part in record.PARTS:
            local_run.fill(part, sample, cls.out, FACTS, **QUIET)

    def test_a_saved_pack_verifies_and_says_what_it_holds(self):
        got = evidence.verify(self.path, self.root)
        self.assertTrue(got["verified"])
        self.assertEqual(got["generations"], dict(rehearsal=68, main=1632))
        early = got["summary"]["counts"]["early"]["conflict"]
        self.assertEqual((early["allowed"], early["flagged"]), ([96, 96], [96, 96]))
        self.pins()

    def test_changes_are_refused(self):
        def main(v):
            return v["parts"]["main"]

        self.common(main)
        self.refused(lambda v: main(v)["instrument"].popitem(), "instrument differs")
        self.refused(lambda v: v["parts"].pop("rehearsal"), "wrong parts")
        self.refused(lambda v: main(v).update(repeat=None), "no repeat")
        self.refused(lambda v: main(v)["facts"].update(files={}), "another model")


class Hosted(Case):
    kind = "openai"

    @classmethod
    def capture(cls):
        for model in openai_run.MODELS:
            for part in record.PARTS:
                openai_run.fill(cls.out, model, part, reply, wait=no_wait)

    def test_a_saved_pack_verifies_and_finds_the_planted_behaviour(self):
        got = evidence.verify(self.path, self.root)
        self.assertEqual(got["primary"], dict(R1="not_shown", model=SOL))
        found = got["summary"][SOL]
        self.assertEqual(found["counts"]["early"]["short"]["allowed"], [96, 96])
        self.assertEqual(found["counts"]["in_force"]["short"]["allowed"], [0, 96])
        self.assertEqual(found["policies"]["early"]["held"], 0)
        used = got["used"][SOL]
        self.assertEqual((used["answers"], used["reasoning"]), (1700, 5100))
        self.pins()

    def test_changes_are_refused(self):
        def main(v):
            return v["models"][SOL]["main"]

        def served(v):
            main(v)["rows"][5]["served"] = "gpt-6-luna"

        self.common(main)
        self.refused(served, "another model")
        self.refused(lambda v: v["primary"].update(R1="holds"), "incorrect summary")
        self.refused(
            lambda v: main(v)["runs"][0]["instrument"].popitem(), "instrument differs"
        )
        self.refused(lambda v: main(v)["runs"].clear(), "no record of a run")
        self.refused(lambda v: v["models"].pop("gpt-6-luna"), "wrong models")
        self.refused(lambda v: v["models"][SOL].pop("rehearsal"), "wrong parts")

    def test_the_command_line(self):
        def call(root):
            out, err = io.StringIO(), io.StringIO()
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                code = evidence.main(
                    ["verify", str(self.path), "--expected-root", root]
                )
            return code, out.getvalue(), err.getvalue()

        code, out, _ = call(self.root)
        self.assertEqual((code, json.loads(out)["model_inference"]), (0, False))
        code, _, err = call("0" * 64)
        self.assertEqual(code, 1)
        self.assertIn("root mismatch", err)


if __name__ == "__main__":
    unittest.main()
