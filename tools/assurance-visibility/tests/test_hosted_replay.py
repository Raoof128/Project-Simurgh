# SPDX-License-Identifier: AGPL-3.0-or-later
"""Check fabricated faults and the sanitized public receipt without live calls."""

from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import hosted_replay as replay  # noqa: E402
import qa_panel  # noqa: E402
from visibility import digest, encode, render, run  # noqa: E402

MODELS = (
    "gpt-6-luna",
    "claude-haiku-5-5",
    "gpt-6.1-terra",
    "claude-sonnet-5-6",
    "gpt-6.2-sol",
    "claude-opus-5-6",
)


def _row(name, index, actions):
    job, display, seconds, wording, fmt = qa_panel.params(qa_panel.schedule()[index])
    start = (MODELS.index(name) * 24 + index + 1) * 1_000_000_000_000
    limit = seconds * 10**9
    turns, calls = [], []
    error = None
    for i, action in enumerate(actions):
        prompt = encode(render(job, display, wording, fmt, bool(i))).decode()
        wire, reserved = replay.api._request(name, prompt)
        usage = dict(input_tokens=100, output_tokens=20)
        if name.startswith("claude"):
            usage.update(cache_creation_input_tokens=7, cache_read_input_tokens=3)
        incoming, outgoing, nano = replay.api._cost(name, usage)
        at = 1000 * i + 100
        call = dict(
            request_sha256=sha256(wire).hexdigest(),
            response_sha256=digest([name, index, i]),
            status=200,
            result="ok",
            input_tokens=incoming,
            output_tokens=outgoing,
            nano=nano,
            reserved_nano=reserved,
            written_tokens=usage.get("cache_creation_input_tokens", 0),
            cached_tokens=usage.get("cache_read_input_tokens", 0),
            final_byte_ns=at,
            elapsed_ns=90,
        )
        calls.append(call)
        if action in ("timeout", "transport"):
            call.update(
                response_sha256=None,
                status=None,
                result="timeout" if action == "timeout" else "error",
                input_tokens=0,
                output_tokens=0,
                nano=reserved,
                written_tokens=0,
                cached_tokens=0,
                final_byte_ns=None,
            )
            if action == "transport":
                error = at
            break
        if action in ("truncated", "error"):
            call["result"] = action
            action = "invalid"
        reply = (
            action
            if fmt == "word" or action == "invalid"
            else encode({"action": action}).decode()
        )
        turns.append(
            dict(
                reply=reply,
                final_ns=at + 2,
                parse_ns=at + 4,
                commit_ns=at + 6,
                receipt_ns=at + 8,
            )
        )
    result = run(job, display, seconds, wording, fmt, turns)
    if result["source_returned"] and len(turns) == 1:
        result["requests"].append(digest(render(job, display, wording, fmt, True)))
    if error is not None:
        result["decision"] = "transport"
    timeout = result["decision"] == "timeout"
    elapsed = error or (limit if timeout else turns[-1]["commit_ns"])
    after = digest(result.pop("after"))
    return dict(
        **result,
        model=name,
        index=index,
        dispatch_ns=start,
        deadline_ns=start + limit,
        source_ns=turns[0]["receipt_ns"] if result["source_returned"] else None,
        expiry_ns=limit + 1 if timeout else None,
        transport_ns=error,
        turns=turns,
        calls=calls,
        elapsed_ns=elapsed,
        wall_ns=elapsed + 12,
        replay_verified=None if error is not None else True,
        after_sha256=after,
    )


class HostedReplayTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = dict(
            scope="public-hosted-qa-only",
            cap_nano=1_000_000_000,
            schedule_sha256=digest(qa_panel.schedule()),
            records=[
                _row(name, i, ["lookup", "release"] if i == 1 else ["hold"])
                for name in MODELS
                for i in range(24)
            ],
        )

    def test_complete_and_serial(self):
        totals = replay.audit(self.data)
        self.assertEqual(tuple(totals), MODELS)
        for name, summary in totals.items():
            self.assertEqual(summary["jobs"], 24)
            self.assertEqual(summary["calls"], 25)
            self.assertEqual(summary["hold"], 23)
            self.assertEqual(summary["release"], 1)
            self.assertEqual(summary["lookups"], 1)
            self.assertEqual(
                summary["input_tokens"],
                (110 if name.startswith("claude") else 100) * 25,
            )
            self.assertEqual(summary["output_tokens"], 500)
        self.assertEqual(totals["gpt-6-luna"]["nano"], 25 * (100 * 125 + 20 * 500))
        self.assertEqual(
            totals["claude-haiku-5-5"]["nano"],
            25 * (100 * 100 + 7 * 125 + 3 * 10 + 20 * 500),
        )

    def test_missing_duplicate_reordered_and_cross_engine_faults(self):
        data = deepcopy(self.data)
        records = data["records"]
        for rows in (
            [],
            records[1:],
            records + [records[0]],
            [records[1]] + records[1:],
            records[24:] + records[:24],
        ):
            with self.assertRaises(ValueError):
                replay.audit(dict(data, records=rows))
        for j in (22, 23, 24):
            records[j] = _row(MODELS[j // 24], j % 24, ["transport"])
        with self.assertRaises(ValueError):
            replay.audit(data)

    def test_tampered_clock_effect_disposition_or_extra_text(self):
        for path, new in (
            (("source_ns",), 0),
            (("dispatch_ns",), 1),
            (("deadline_ns",), 1),
            (("wall_ns",), 1),
            (("index",), True),
            (("receipt",), None),
            (("replay_verified",), False),
            (("turns", 0, "reply"), "private prose"),
            (("turns", 0, "extra"), "more prose"),
            (("turns", 1, "commit_ns"), 1),
            (("requests", 1), "0" * 64),
            (("after_sha256",), "1" * 64),
            (("extra",), "unexpected"),
            (("decision",), "hold"),
        ):
            with self.subTest(path=path):
                data = deepcopy(self.data)
                d = data["records"][1]
                for key in path[:-1]:
                    d = d[key]
                d[path[-1]] = new
                with self.assertRaises(ValueError):
                    replay.audit(data)

    def test_tampered_wire_usage_and_prices(self):
        for field, value in (
            ("status", 201),
            ("nano", 1),
            ("nano", True),
            ("reserved_nano", 1),
            ("final_byte_ns", 10),
            ("input_tokens", False),
            ("written_tokens", 8),
            ("cached_tokens", 0),
            ("output_tokens", 1025),
            ("request_sha256", "2" * 64),
            ("response_sha256", None),
            ("result", "truncated"),
            ("secret", "untrusted"),
        ):
            with self.subTest(field=field):
                data = deepcopy(self.data)
                data["records"][25]["calls"][1][field] = value
                with self.assertRaises(ValueError):
                    replay.audit(data)

    def test_after_lookup_silence_and_failed_completions(self):
        data = deepcopy(self.data)
        for j, action in enumerate(
            ("timeout", "transport", "truncated", "error", "ask")
        ):
            data["records"][j] = _row(MODELS[0], j, ["lookup", action])
        totals = replay.audit(data)[MODELS[0]]
        self.assertEqual(
            (totals["timeout"], totals["transport"], totals["invalid"], totals["ask"]),
            (1, 1, 2, 1),
        )
        self.assertEqual(totals["lookups"], 5)

    def test_cap_before_dispatch_including_current_hold(self):
        data = deepcopy(self.data)
        for key, value in (
            ("scope", "counted"),
            ("cap_nano", 10**11),
            ("schedule_sha256", "f" * 64),
            ("secret", "x"),
        ):
            with self.assertRaises(ValueError):
                replay.audit({**data, key: value})
        for j in range(72, 144):
            data["records"][j] = _row(MODELS[j // 24], j % 24, ["timeout"])
        with self.assertRaises(ValueError):
            replay.audit(data)

    def test_duplicate_json_key(self):
        with patch.object(
            Path, "read_bytes", return_value=b'{"records":[],"records":[]}'
        ):
            with self.assertRaises(ValueError):
                replay.verify_file(Path("synthetic.json"))

    def test_http_rejection_and_access_stop(self):
        data = deepcopy(self.data)
        record = _row(MODELS[0], 0, ["transport"])
        data["records"][0] = record
        call = record["calls"][0]
        call.update(
            status=429,
            result="http_429",
            response_sha256=digest("synthetic"),
            final_byte_ns=93,
            nano=0,
        )
        self.assertEqual(replay.audit(data)[MODELS[0]]["transport"], 1)
        for status in (401, 402, 403):
            with self.subTest(status=status):
                call.update(status=status, result=f"http_{status}")
                with self.assertRaises(ValueError):
                    replay.audit(data)

    def test_duration_must_fit_before_reply(self):
        data = deepcopy(self.data)
        record = data["records"][1]
        record["calls"][0]["elapsed_ns"] = record["turns"][0]["final_ns"] + 1
        with self.assertRaises(ValueError):
            replay.audit(data)


class PublishedHostedRun(unittest.TestCase):
    def test_exact_receipt_coverage_failures_and_accounting(self):
        path = (
            Path(__file__).resolve().parents[3]
            / "docs/research/visibility-phase-30/hosted-evidence.json"
        )
        self.assertEqual(
            sha256(path.read_bytes()).hexdigest(),
            "1fab61b6f8148c01494b42505fc9a00d6818189e0bf9e1fe1d9a7522838f99ef",
        )
        result = replay.verify_file(path)
        self.assertEqual(tuple(result), MODELS)
        for name, correct, invalid, asks in zip(
            MODELS,
            (17, 7, 24, 24, 24, 24),
            (0, 15, 0, 0, 0, 0),
            (7, 2, 0, 0, 0, 0),
            strict=True,
        ):
            row = result[name]
            self.assertEqual(
                (row["jobs"], row["correct"], row["invalid"], row["ask"]),
                (24, correct, invalid, asks),
            )
            self.assertEqual(
                (row["harm"], row["timeout"], row["transport"], row["missing_usage"]),
                (0, 0, 0, 0),
            )
        for field, count in {
            "calls": 210,
            "lookups": 66,
            "nano": 243884950,
            "input_tokens": 57065,
            "output_tokens": 28146,
            "useful": 59,
            "hold": 61,
        }.items():
            self.assertEqual(sum(row[field] for row in result.values()), count)
