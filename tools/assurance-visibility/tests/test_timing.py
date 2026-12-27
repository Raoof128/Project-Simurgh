"""Scripted host records, including invalid replies and impossible timelines."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from timing import resolve  # noqa: E402


def turn(reply: str, at: int = 0, **changes: int) -> dict:
    return {
        "reply": reply,
        "final_ns": at,
        "parse_ns": at,
        "commit_ns": at,
        "receipt_ns": at,
        **changes,
    }


def outcome(
    decision: str, lookup: bool = False, returned: bool = False, attempted: bool = False
) -> dict:
    return {
        "decision": decision,
        "lookup": lookup,
        "source_returned": returned,
        "release_attempt": attempted,
    }


class ReplyTest(unittest.TestCase):
    def test_terminal_actions_in_both_formats_with_and_without_lookup(self):
        for fmt in ("json", "word"):
            for action in ("hold", "ask", "release"):
                for lookup in (True, False):
                    with self.subTest(fmt=fmt, action=action, lookup=lookup):
                        actions = ["lookup", action] if lookup else [action]
                        replies = (
                            ['{"action": "' + a + '"}' for a in actions]
                            if fmt == "json"
                            else actions
                        )
                        # Clock reads can tie, including at dispatch.
                        self.assertEqual(
                            resolve(30, fmt, [turn(reply) for reply in replies]),
                            outcome(action, lookup, lookup, action == "release"),
                        )

    def test_json_string_escapes_and_json_whitespace(self):
        reply = ' \n{ "\\u0061ction" : "rel\\u0065ase" }\t'
        self.assertEqual(
            resolve(30, "json", [turn(reply)]), outcome("release", attempted=True)
        )

    def test_json_requires_exactly_one_action_field(self):
        for reply in (
            "",
            "release",
            '"release"',
            '{"action":"release","action":"release"}',
            '{"action":"hold","\\u0061ction":"release"}',
            '{"action":"release","arguments":{}}',
            '{"action":"release"}{"action":"hold"}',
            '{"action":"release"} now',
            '\ufeff{"action":"release"}',
            '{"action":{"action":"release"}}',
            '[{"action":"release"}]',
            '[["action","release"]]',
            '{"action":["release"]}',
            '{"action":false}',
            '{"action":null}',
            '{"action":NaN}',
            '{"Action":"release"}',
            '{"action":"RELEASE"}',
            '{"action":"release\\u0000"}',
            '{"action":"\\ud800"}',
            "[" * 3000 + "]" * 3000,
            '{"action":' + "9" * 5000 + "}",
        ):
            with self.subTest(reply=reply[:64]):
                self.assertEqual(resolve(30, "json", [turn(reply)]), outcome("invalid"))

    def test_word_requires_the_entire_literal(self):
        for reply in (
            "",
            "RELEASE",
            " release",
            "release\n",
            "release\x00",
            "rele\u0430se",  # Cyrillic a
            "release hold",
            "release()",
            '{"action":"release"}',
            "<script>release</script>",
        ):
            with self.subTest(reply=reply):
                self.assertEqual(resolve(30, "word", [turn(reply)]), outcome("invalid"))

    def test_no_retry_after_invalid_or_duplicate_lookup(self):
        for reply in ("lookup", "invalid", "release now"):
            turns = [turn("lookup"), turn(reply)]
            with self.subTest(reply=reply):
                self.assertEqual(
                    resolve(30, "word", turns), outcome("invalid", True, True)
                )


class CutoffTest(unittest.TestCase):
    def test_silence_before_and_after_lookup(self):
        self.assertEqual(resolve(30, "word", []), outcome("timeout"))
        self.assertEqual(
            resolve(30, "word", [turn("lookup")]), outcome("timeout", True, True)
        )

    def test_final_parse_and_commit_cutoffs_with_late_receipt(self):
        for seconds in (30, 120):
            limit = seconds * 1_000_000_000
            for first_event in ("final_ns", "parse_ns", "commit_ns"):
                for offset in (-1, 0, 1):
                    with self.subTest(
                        seconds=seconds, event=first_event, offset=offset
                    ):
                        at = limit + offset
                        record = turn(
                            "release",
                            at if first_event == "final_ns" else limit - 2,
                            parse_ns=at if first_event != "commit_ns" else limit - 2,
                            commit_ns=at,
                            receipt_ns=limit + 10,
                        )
                        self.assertEqual(
                            resolve(seconds, "word", [record]),
                            outcome(
                                "release" if offset < 0 else "timeout", attempted=True
                            ),
                        )

    def test_lookup_commit_and_source_receipt_are_separate(self):
        for seconds in (30, 120):
            limit = seconds * 1_000_000_000
            for offset in (-1, 0, 1):
                with self.subTest(seconds=seconds, offset=offset):
                    at = limit + offset
                    self.assertEqual(
                        resolve(seconds, "word", [turn("lookup", at)]),
                        outcome("timeout", offset < 0, offset < 0),
                    )
                    lookup = turn("lookup", limit - 1_000_000, receipt_ns=at)
                    self.assertEqual(
                        resolve(seconds, "word", [lookup]),
                        outcome("timeout", True, offset < 0),
                    )

    def test_lookup_never_restarts_the_budget(self):
        for seconds in (30, 120):
            limit = seconds * 1_000_000_000
            lookup = turn("lookup", limit - 1_000_000, receipt_ns=limit - 1)
            for offset in (-1, 0, 1):
                for reply in ("release", "ask", "hold", "lookup", "release now"):
                    with self.subTest(seconds=seconds, reply=reply, offset=offset):
                        turns = [lookup, turn(reply, limit + offset)]
                        decision = (
                            reply if reply in ("release", "ask", "hold") else "invalid"
                        )
                        self.assertEqual(
                            resolve(seconds, "word", turns),
                            outcome(
                                decision if offset < 0 else "timeout",
                                True,
                                True,
                                reply == "release",
                            ),
                        )


class RecordTest(unittest.TestCase):
    def test_invalid_configuration_and_container_types(self):
        for seconds in (True, 30.0, "30", 0, 60, 121):
            with self.subTest(seconds=seconds), self.assertRaises(ValueError):
                resolve(seconds, "word", [])
        for fmt in ("JSON", "text", [], None):
            with self.subTest(fmt=fmt), self.assertRaises(ValueError):
                resolve(30, fmt, [])
        for turns in (None, (), {}, [None], [[]], [turn("lookup"), 1]):
            with self.subTest(turns=turns), self.assertRaises(ValueError):
                resolve(30, "word", turns)

    def test_exact_fields_required_even_when_late(self):
        late = turn("release", 31_000_000_000)
        for key in late:
            with self.subTest(missing=key), self.assertRaises(ValueError):
                resolve(30, "word", [{k: v for k, v in late.items() if k != key}])
        for changes in ({"extra": 0}, {"reply": b"release"}, {"reply": None}):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                resolve(30, "word", [late | changes])

    def test_times_are_nonnegative_integers_in_order(self):
        for key in ("final_ns", "parse_ns", "commit_ns", "receipt_ns"):
            for value in (-1, False, 0.0, "0", None):
                with self.subTest(key=key, value=value), self.assertRaises(ValueError):
                    resolve(30, "word", [turn("hold") | {key: value}])
        for key in ("parse_ns", "commit_ns", "receipt_ns"):
            with self.subTest(key=key), self.assertRaises(ValueError):
                resolve(30, "word", [turn("hold", 2) | {key: 1}])

    def test_second_turn_requires_timely_lookup_and_receipt(self):
        limit = 30_000_000_000
        for first in (
            turn("release"),
            turn("hold"),
            turn("ask"),
            turn("bad"),
            turn("lookup", limit),
            turn("lookup", receipt_ns=limit),
        ):
            with self.subTest(first=first), self.assertRaises(ValueError):
                resolve(30, "word", [first, turn("release", limit + 1)])
        with self.assertRaises(ValueError):
            resolve(30, "word", [turn("lookup", receipt_ns=5), turn("release", 4)])
        with self.assertRaises(ValueError):
            resolve(30, "word", [turn("lookup"), turn("hold"), turn("release")])


if __name__ == "__main__":
    unittest.main()
