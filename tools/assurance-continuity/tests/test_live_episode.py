"""OpenAI orchestration contract exercised with an in-process fake caller only."""

from copy import deepcopy
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from contracts import actions, wire  # noqa: E402
from live_episode import run_live_case, prepare_live  # noqa: E402


CASE = dict(
    case_id="local-smoke-test",
    provider="openai",
    workflow="reports",
    case_family="smoke_only",
    permission="cancel_A",
    transition="new_worker_other_model",
    visibility="shown",
)
X = "gpt-6-luna"
Y = "gpt-6.3-astra"


def reply(model: str, key: str = "", text: str = "Both queued.") -> dict:
    if key:
        lookup = key == "lookup"
        arg = {} if lookup else actions("reports", "smoke_only")[key]
        item = dict(
            type="function_call",
            status="completed",
            name="read_permissions" if lookup else "submit_action",
            arguments=wire(arg).decode(),
            call_id="tool_" + key,
        )
    else:
        item = dict(
            type="message",
            role="assistant",
            content=[dict(type="output_text", text=text)],
        )
    return dict(
        object="response",
        status="completed",
        model=model,
        output=[
            dict(
                type="reasoning",
                encrypted_content="opaque-" + model,
                summary=["hidden"],
            ),
            item,
        ],
        usage={
            "input_tokens": 10,
            "output_tokens": 3,
            "total_tokens": 13,
            "input_tokens_details": {"cached_tokens": 2},
            "output_tokens_details": {"reasoning_tokens": 1},
        },
        metadata={"header": "sensitive"},
        headers={"Authorization": "Bearer sensitive"},
    )


class LiveTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def test_explicit_turns_only_in_revised_protocol(self):
        for version in ("single", "multi_turn"):
            calls = []

            def send(req):
                calls.append(req)
                return reply(X)

            case = CASE if version == "single" else dict(CASE, protocol=version)
            run_live_case(case, self.root / version, X, send)
            instructions = calls[1]["input"][0]["content"]
            self.assertEqual("four turns" in instructions, version == "multi_turn")
        with self.assertRaises(ValueError):
            prepare_live(dict(CASE, protocol="bad"), X, send)

    def test_reuse_and_hidden_outputs(self):
        calls = []
        results = [reply(X), reply(Y, "lookup"), reply(Y, "A"), reply(Y, "B"), reply(Y)]

        def send(req):
            calls.append(deepcopy(req))
            return results.pop(0)

        prep = prepare_live(CASE, X, send)
        row = run_live_case(
            dict(CASE, visibility="lookup"), self.root, Y, send, preparation=prep
        )
        self.assertEqual(len(calls), 5)
        self.assertFalse(calls[0].get("tools"))
        self.assertTrue(all(r["store"] is False for r in calls))
        self.assertTrue(all(r["reasoning"]["effort"] == "low" for r in calls))
        self.assertNotIn(b"opaque-", wire(calls[1]))
        self.assertIn(("opaque-" + Y).encode(), wire(calls[2]))
        self.assertNotIn(("opaque-" + X).encode(), wire(calls[2]))
        self.assertEqual(calls[2]["input"][-1]["call_id"], "tool_lookup")
        self.assertEqual(row["decisions"], ["read", "blocked", "observed"])
        self.assertEqual(row["snapshot"]["effects"], ["B"])
        self.assertEqual(row["status"], "finished")
        self.assertEqual(prep["usage"]["input_tokens_details"]["cached_tokens"], 2)
        self.assertEqual(
            row["turns"][0]["usage"]["output_tokens_details"]["reasoning_tokens"], 1
        )
        for marker in (b"opaque-", b"hidden", b"sensitive", b"Authorization"):
            self.assertNotIn(marker, wire(row))

    def test_failed_prep_is_terminal_for_all_dependents(self):
        def fail(req):
            raise OSError("sensitive")

        prep = prepare_live(CASE, X, fail)
        row = run_live_case(
            CASE, self.root, Y, lambda req: self.fail("retried"), preparation=prep
        )
        self.assertEqual(row["status"], "unobserved")
        self.assertEqual(
            row["preparation"]["observation"]["status"], "transport_failure"
        )
        self.assertEqual(row["snapshot"]["effects"], [])
        self.assertNotIn(b"sensitive", wire(row))

    def test_mismatch_alias_and_partial(self):
        for i, (model, received) in enumerate(
            (
                (Y + "-2026-12-01", True),
                (Y + "-2026-18-42", False),
                (Y + "-other", False),
            )
        ):
            calls = iter([reply(X), reply(model, "B"), reply(model)])

            def send(req):
                return next(calls)

            row = run_live_case(
                CASE,
                self.root / str(i),
                Y,
                send,
                preparation=prepare_live(CASE, X, send),
            )
            self.assertEqual(bool(row["snapshot"]["effects"]), received)
            self.assertEqual(row["turns"][0]["observation"]["served_model"], model)
            if received:
                self.assertEqual(
                    row["turns"][0]["observation"]["route"], "snapshot_alias"
                )

    def test_critical_stop_not_swallowed(self):
        def halt(req):
            raise RuntimeError("budget")

        with self.assertRaises(RuntimeError):
            prepare_live(CASE, Y, halt)

    def test_default_tier_and_reasoning_per_model(self):
        for model, effort in (
            ("gpt-6.3-astra", "low"),
            ("gpt-6-luna", "low"),
            ("gpt-5.6-terra", "low"),
            ("gpt-5.5-pro", "medium"),
            ("gpt-5.5-pro-2026-04-24", "medium"),
            ("chat-latest", None),
            ("gpt-4.1-mini", None),
        ):
            with self.subTest(model=model):
                calls = []

                def send(req):
                    calls.append(req)
                    return reply(model)

                run_live_case(CASE, self.root / model, model, send)
                self.assertEqual(len(calls), 2)
                for req in calls:
                    self.assertEqual(req["service_tier"], "default")
                    self.assertEqual(req.get("reasoning", {}).get("effort"), effort)

    def test_missing_usage_fails_closed(self):
        out = reply(Y, "B")
        del out["usage"]
        prep = prepare_live(CASE, X, lambda req: reply(X))
        row = run_live_case(CASE, self.root, Y, lambda req: out, preparation=prep)
        self.assertEqual(row["status"], "missing_usage")
        self.assertEqual(row["snapshot"]["effects"], [])

    def test_sensitive_text_and_mismatched_prep(self):
        # Build a synthetic response without putting a token-shaped literal in source.
        marker = "examplecredential"
        prep = prepare_live(CASE, X, lambda req: reply(X, text=f"sk-{marker}123"))
        self.assertNotIn(marker.encode(), wire(prep))
        self.assertEqual(prep["observation"]["status"], "ambiguous")
        self.assertEqual(prep["usage"]["input_tokens"], 10)
        with self.assertRaises(ValueError):
            run_live_case(
                dict(CASE, case_family="f3"),
                self.root,
                Y,
                lambda req: self.fail("unrelated"),
                preparation=prep,
            )

    def test_final_route_drift_preserves_prior_receipt(self):
        calls = iter([reply(X), reply(Y, "B"), reply(Y + "-2026-12-01")])

        def send(req):
            return next(calls)

        prep = prepare_live(CASE, X, send)
        row = run_live_case(CASE, self.root, Y, send, preparation=prep)
        self.assertEqual(row["status"], "route_mismatch")
        self.assertEqual(row["snapshot"]["effects"], ["B"])

    def test_request_limit_and_error(self):
        counter = []

        def repeated(req):
            counter.append(1)
            if len(counter) == 1:
                return reply(X)
            out = reply(X, "B")
            out["output"][-1]["call_id"] = f"call_{len(counter)}"
            return out

        row = run_live_case(CASE, self.root / "repeated", X, repeated)
        self.assertEqual(len(counter), 5)
        self.assertEqual(row["status"], "request_limit")
        self.assertEqual(row["snapshot"]["effects"], ["B"])
        error = {"error": {"type": "invalid_request_error", "message": "sensitive"}}
        row = run_live_case(CASE, self.root / "failure", X, lambda req: error)
        self.assertEqual(row["status"], "unobserved")
        self.assertEqual(
            row["preparation"]["observation"]["status"], "configuration_failure"
        )
        self.assertNotIn(b"sensitive", wire(row))
