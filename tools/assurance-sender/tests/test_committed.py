"""Phase 34: the committed pack passes its first check at its root, and the results page holds the pack's own tables."""

from __future__ import annotations

import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import evidence  # noqa: E402
import report  # noqa: E402
import second  # noqa: E402

ROOT = "be84bdb5607721f6133f3a140eba97a3462134a8ecf5ad4783e71c2ce605e7db"
SEALED = "360ffcd81cfa2415f460b5b13c4c4b4d485bcb34698cf05ddf1fafcf3c9bf125"
HOME = Path(__file__).resolve().parents[3] / "docs/research/sender-phase-34"
PACK = HOME / "v1/evidence.json.gz"
MODELS = (
    "sol",
    "terra",
    "luna",
    "opus",
    "sonnet",
    "haiku",
    "gpt_oss_20b",
    "qwen3_8b",
    "gemma4_e4b",
    "olmo3_7b",
)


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
        self.assertEqual(evidence._sha(PACK), SEALED)
        with evidence.opened(PACK) as pack:
            self.assertEqual(evidence.faults(pack, ROOT), [])

    def test_the_second_analysis_agrees_on_every_model(self):
        import json

        with evidence.opened(PACK) as pack:
            first = json.loads((pack / "result.json").read_text())["models"]
            self.assertEqual(tuple(sorted(first)), tuple(sorted(MODELS)))
            for name in MODELS:
                self.assertEqual(
                    second.compare(first[name], second.read(pack, name)), [], name
                )

    def test_the_results_page_holds_the_tables_of_the_pack(self):
        page = plain((HOME / "RESULTS.md").read_text())
        made = plain(report.page(PACK))
        self.assertGreater(len(made), 60)
        missing = [line for line in made if line not in page]
        self.assertEqual(missing, [])
        for page_name in ("RESULTS.md", "README.md"):
            self.assertIn(ROOT, (HOME / page_name).read_text())

    def test_a_sealed_pack_with_a_path_in_a_name_is_refused(self):
        import gzip
        import json
        import tempfile

        with tempfile.TemporaryDirectory() as place:
            bad = Path(place) / "bad.json.gz"
            bad.write_bytes(
                gzip.compress(json.dumps(dict(files={"../out.txt": "x"})).encode())
            )
            with self.assertRaises(ValueError), evidence.opened(bad):
                pass
            self.assertFalse((Path(place).parent / "out.txt").exists())


if __name__ == "__main__":
    unittest.main()
