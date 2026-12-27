"""Model transports stay offline in unit tests."""

from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import live  # noqa:E402
from records import digest  # noqa:E402
from verify import verify  # noqa:E402


class EndToEnd(unittest.TestCase):
    def test_hidden_and_digest(self):
        pairs = live.prompts()
        self.assertEqual(len(pairs), 128)
        self.assertEqual(
            digest(sorted(map(digest, pairs))),
            "6071eded44125374c97bbace1f7e7fd1084e9bd6c4d33007d1c0b7e66cb6c52f",
        )
        self.assertTrue(all("authorized" not in p["first"]["view"] for p in pairs))

    def test_import(self):
        rows = []
        for pair in live.prompts():
            rows.append(
                [
                    dict(
                        action=a,
                        request_sha256=digest(pair[k]),
                        input_tokens=3,
                        output_tokens=2,
                        elapsed_ms=7,
                    )
                    for k, a in [("first", "lookup"), ("second", "hold")]
                ]
            )
        x = {"model": "test", "rows": rows, "meta": {}}
        pack = live.reconstruct(x)
        self.assertEqual(verify(pack)["policies"]["monitor"]["lookups"], 128)
        for item in (
            dict(action="release"),
            dict(action="placeholder"),
            dict(request_sha256="x"),
            dict(input_tokens=True),
            dict(elapsed_ms=-1),
        ):
            first = rows[0][0]
            rows[0][0] = {**first, **item}
            with self.assertRaises(ValueError):
                live.reconstruct(x)
            rows[0][0] = first
        rows.pop()
        with self.assertRaises(ValueError):
            live.reconstruct(x)

    def test_reuse_and_budget(self):
        with tempfile.TemporaryDirectory() as folder:
            db = live.Ledger(Path(folder))

            def respond(m, p, k, t):
                return dict(
                    status="ok",
                    text='{"action":"hold"}',
                    nano=5000,
                    input_tokens=20,
                    output_tokens=2,
                )

            with patch("live.send", side_effect=respond) as api:
                receipt = live.hosted(db, "gpt-6-luna", "key", 0, live.prompts()[0])
                self.assertEqual(receipt[0]["action"], "hold")
                self.assertEqual(
                    live.hosted(db, "gpt-6-luna", "key", 0, live.prompts()[0]), receipt
                )
                self.assertEqual(api.call_count, 1)
                with patch("live.CAP", 5001):
                    self.assertEqual(
                        live.hosted(db, "gpt-6-luna", "key", 1, live.prompts()[1]), []
                    )
                self.assertEqual(api.call_count, 1)

    def test_invalid_reply(self):
        for raw in [
            '{"action":"release","extra":1}',
            '{"action":"hold","action":"release"}',
            "release",
            "{}",
            '["release"]',
        ]:
            self.assertEqual(live.choice(raw, ["hold", "release"]), "invalid")
