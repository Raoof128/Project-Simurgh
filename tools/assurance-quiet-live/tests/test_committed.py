"""Phase 36: the committed pack passes its check at its root, and the results page holds the pack's own tables."""

from __future__ import annotations

import gzip
import hashlib
import json
import re
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import held  # noqa: E402
import pack  # noqa: E402
import results  # noqa: E402

ROOT = "f075e602fd6794ca82d310c2586a6973d81231529b81ce77274541bd067281be"
HOME = Path(__file__).resolve().parents[3] / "docs/research/quiet-live-phase-36"
PACK = HOME / "v1/evidence.json.gz"
HELD_ROOT = "db2485896bfa6065164bbd273cb5bdc9b3cb326bdef82d464552150de4fdd1f1"
HELD = HOME / "v2-held/evidence.json.gz"


def plain(text: str) -> list[str]:
    """The lines of a page without the spacing that a formatter adds to a table."""
    lines = []
    for line in text.splitlines():
        if line.startswith("|"):
            cells = [
                re.sub(r"^:?-+:?$", "---", cell.strip())
                for cell in line.strip().strip("|").split("|")
            ]
            lines.append("|".join(cells))
        elif line.strip():
            lines.append(line.strip())
    return lines


def changed(files: dict[str, str], folder: str) -> Path:
    path = Path(folder) / "evidence.json.gz"
    held = dict(files=files, root=pack.root_of(files))
    path.write_bytes(
        gzip.compress(json.dumps(held, sort_keys=True).encode(), 9, mtime=0)
    )
    return path


class Committed(unittest.TestCase):
    def test_the_pack_passes_its_check_at_its_root(self):
        self.assertEqual(pack.faults(PACK, ROOT), [])
        self.assertEqual(
            pack.faults(PACK, "0" * 64), ["the root is not the expected one"]
        )

    def test_the_files_are_the_ones_whose_digests_the_page_gave(self):
        page = (HOME / "RESULTS.md").read_text()
        given = dict(
            re.findall(r"\| `([a-z_.0-9]+\.json)`\s*\| `([0-9a-f]{64})` \|", page)
        )
        self.assertEqual(given, pack.PUBLISHED)
        files, _ = pack.opened(PACK)
        self.assertEqual(
            {
                name: hashlib.sha256(text.encode()).hexdigest()
                for name, text in files.items()
            },
            given,
        )
        self.assertEqual(
            (HOME / "v1/ROOT.sha256").read_text().strip(),
            hashlib.sha256(PACK.read_bytes()).hexdigest(),
        )
        self.assertIn(ROOT, page)

    def test_the_results_page_holds_the_tables_that_the_pack_gives(self):
        page = plain((HOME / "RESULTS.md").read_text())
        made = plain("\n".join(results.sections(pack.rows(pack.opened(PACK)[0]))))
        self.assertGreater(len(made), 30)
        self.assertEqual([line for line in made if line not in page], [])

    def test_every_result_is_headed_as_not_signed_in(self):
        for name in ("RESULTS.md", "README.md"):
            head = (HOME / name).read_text().split("\n## ", 1)[0]
            self.assertIn("not signed in", head, name)

    def test_a_count_that_is_changed_is_seen(self):
        files, _ = pack.opened(PACK)
        with tempfile.TemporaryDirectory() as folder:
            name = "codex.off.0.json"
            row = json.loads(files[name])
            row["runs"][0]["up"] = {"telemetry.invalid": 1}
            got = pack.faults(
                changed(files | {name: json.dumps(row, sort_keys=True) + "\n"}, folder)
            )
            self.assertIn(
                f"{name} is not the file whose digest was given on 1 January", got
            )
            # A file under another's name, each with its own right digest somewhere, is seen too.
            swapped = files | {"gemini.off.0.json": files["gemini.off.1.json"]}
            self.assertTrue(pack.faults(changed(swapped, folder)))
            one_less = {k: v for k, v in files.items() if k != name}
            self.assertTrue(
                pack.faults(changed(one_less, folder))[0].startswith(
                    "the pack cannot be read"
                )
            )


class HeldRun(unittest.TestCase):
    def test_the_second_pack_passes_its_check_at_its_root(self):
        self.assertEqual(held.faults(HELD, HELD_ROOT), [])
        self.assertEqual(
            held.faults(HELD, "0" * 64), ["the root is not the expected one"]
        )
        self.assertEqual(
            (HOME / "v2-held/ROOT.sha256").read_text().strip(),
            hashlib.sha256(HELD.read_bytes()).hexdigest(),
        )

    def test_its_page_holds_the_tables_that_the_pack_gives_and_the_limit_on_top(self):
        text = (HOME / "RESULTS_HELD.md").read_text()
        page = plain(text)
        made = plain("\n".join(results.sections(pack.rows(pack.opened(HELD)[0]))))
        self.assertGreater(len(made), 30)
        self.assertEqual([line for line in made if line not in page], [])
        self.assertIn("not signed in", text.split("\n## ", 1)[0])
        self.assertIn(HELD_ROOT, text)

    def test_a_run_that_was_not_held_is_seen(self):
        files, _ = pack.opened(HELD)
        with tempfile.TemporaryDirectory() as folder:
            name = "codex.off.0.json"
            row = json.loads(files[name])
            row["held"] = 47
            got = held.faults(
                changed(files | {name: json.dumps(row, sort_keys=True) + "\n"}, folder)
            )
            self.assertIn(
                f"{name} was not held once in every run for the time of the amendment",
                got,
            )
            row = json.loads(files[name])
            row["runs"][0]["seconds"] = 0.4
            got = held.faults(
                changed(files | {name: json.dumps(row, sort_keys=True) + "\n"}, folder)
            )
            self.assertIn(f"{name} has a run that was shorter than the hold", got)
            # The first pack is not a pack of the second run.
            self.assertTrue(held.faults(PACK))

    def test_the_first_run_is_untouched_by_the_second(self):
        self.assertEqual(pack.faults(PACK, ROOT), [])


if __name__ == "__main__":
    unittest.main()
