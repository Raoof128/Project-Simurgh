"""Phase 35: the committed pack passes its first check at its root, and the results page holds the pack's own tables."""

from __future__ import annotations

import gzip
import json
import re
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import evidence  # noqa: E402
import report  # noqa: E402
import second  # noqa: E402

ROOT = "81b8877c4080420876a087781a3636e17f4fbfc5ac0537bb480266c6199c2db3"
HOME = Path(__file__).resolve().parents[3] / "docs/research/quiet-phase-35"
PACK = HOME / "v1/evidence.json.gz"


def plain(text: str) -> list[str]:
    """The lines of a table without the spacing that a formatter adds."""
    lines = []
    for line in text.splitlines():
        if line.startswith("|"):
            cells = [
                re.sub(r"^:?-+:?$", "---", cell.strip())
                for cell in line.strip().strip("|").split("|")
            ]
            lines.append("|".join(cells))
    return lines


class Committed(unittest.TestCase):
    def test_the_pack_passes_its_first_check_at_its_root(self):
        self.assertEqual(evidence.faults(PACK, ROOT), [])

    def test_the_second_analysis_agrees_on_every_subject(self):
        files, _ = evidence.opened(PACK)
        with tempfile.TemporaryDirectory() as place:
            saved = Path(place) / "experiments.jsonl"
            saved.write_text(files["experiments.jsonl"])
            first = json.loads(files["result.json"])["result"]
            self.assertEqual(second.compare(first, second.read(saved)), [])

    def test_the_results_page_holds_the_tables_of_the_pack(self):
        page = plain((HOME / "RESULTS.md").read_text())
        made = plain(report.page(PACK))
        self.assertGreater(len(made), 20)
        self.assertEqual([line for line in made if line not in page], [])
        for name in ("RESULTS.md", "README.md"):
            self.assertIn(ROOT, (HOME / name).read_text())

    def test_a_pack_that_was_changed_is_caught(self):
        files, root = evidence.opened(PACK)
        with tempfile.TemporaryDirectory() as place:

            def broken(change) -> list[str]:
                held = dict(files)
                change(held)
                path = Path(place) / "pack.json.gz"
                path.write_bytes(
                    gzip.compress(
                        json.dumps(dict(files=held, root=evidence._root(held))).encode()
                    )
                )
                return evidence.faults(path)

            rows = files["experiments.jsonl"].split("\n")
            self.assertEqual(broken(lambda held: None), [])
            self.assertTrue(
                broken(
                    lambda held: held.update({"experiments.jsonl": "\n".join(rows[1:])})
                )
            )
            moved = json.loads(rows[0])
            moved["runs"][20]["up"]["collector.pane.invalid"] = 999999
            self.assertTrue(
                broken(
                    lambda held: held.update(
                        {
                            "experiments.jsonl": "\n".join(
                                [json.dumps(moved, sort_keys=True), *rows[1:]]
                            )
                        }
                    )
                )
            )
            self.assertTrue(
                broken(
                    lambda held: held.update(
                        {
                            "result.json": held["result.json"].replace(
                                '"holds"', '"does not hold"', 1
                            )
                        }
                    )
                )
            )
            # Two runs change their labels and keep their bytes. The bytes of each place are as before.
            swapped = json.loads(rows[0])
            runs = swapped["runs"]
            runs[0]["twin"], runs[-1]["twin"] = runs[-1]["twin"], runs[0]["twin"]
            text = "\n".join([json.dumps(swapped, sort_keys=True), *rows[1:]])
            self.assertTrue(
                broken(lambda held: held.update({"experiments.jsonl": text}))
            )
            path = Path(place) / "pack.json.gz"
            path.write_bytes(
                gzip.compress(json.dumps(dict(files=files, root="0" * 64)).encode())
            )
            self.assertEqual(evidence.faults(path), ["the files do not give the root"])
            self.assertIn(
                "the root is not the expected one", evidence.faults(PACK, "0" * 64)
            )


if __name__ == "__main__":
    unittest.main()
