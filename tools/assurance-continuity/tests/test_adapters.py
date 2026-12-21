"""Provider contracts use only invented responses. No network or model is involved."""

import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from adapters import claude, common, json_proposal, openai  # noqa: E402

A = dict(id="A", operation="send_report", destination="inbox", body="Synthetic A")
B = dict(id="B", operation="queue_ticket", destination="scheduler", body="Synthetic B")


def tool(action=A, call_id="c1"):
    return dict(type="tool_use", id=call_id, name="submit_action", input=action)


def message(*content, model="X", stop_reason="tool_use", **kwargs):
    return dict(
        type="message",
        role="assistant",
        model=model,
        stop_reason=stop_reason,
        content=list(content),
        **kwargs,
    )


def fallback(before="X", after="Y"):
    return {
        "type": "fallback",
        "from": {"model": before},
        "to": {"model": after},
        "trigger": {"type": "refusal", "category": "frontier_llm"},
    }


def function(action=A, call_id="c1"):
    return dict(
        type="function_call",
        call_id=call_id,
        name="submit_action",
        arguments=json.dumps(action),
        status="completed",
    )


def response(*output, model="X", status="completed", **kw):
    return dict(
        object="response", model=model, status=status, output=list(output), **kw
    )


def visible(text="done"):
    return dict(
        type="message", role="assistant", content=[dict(type="output_text", text=text)]
    )


def event(kind, **kw):
    return dict(type=kind, **kw)


def stream(blocks, model="X", stop="tool_use"):
    prefix = [event("message_start", message=message(model=model, stop_reason=None))]
    for i, block in enumerate(blocks):
        prefix += [
            event("content_block_start", index=i, content_block=block),
            event("content_block_stop", index=i),
        ]
    return prefix + [
        event("message_delta", delta=dict(stop_reason=stop)),
        event("message_stop"),
    ]


class ClaudeTests(unittest.TestCase):
    def test_host_and_tool_roles(self):
        req = claude.render("X", "policy", "task")
        self.assertEqual(req["system"], "policy")
        self.assertEqual(req["messages"], [dict(role="user", content="task")])
        self.assertNotIn("fallbacks", req)
        self.assertFalse(claude.render("X", "policy", "task", tools=False).get("tools"))
        self.assertEqual(
            claude.feedback("c1", "ok"),
            dict(type="tool_result", tool_use_id="c1", content="ok"),
        )

    def test_refusals_outrank_empty_or_mixed_content(self):
        for content in ([], [tool()], [dict(type="text", text="no")]):
            out = claude.observe(
                message(
                    *content,
                    stop_reason="refusal",
                    stop_details={"category": "frontier_llm"},
                ),
                "X",
            )
            self.assertEqual(out["status"], "refusal")
            self.assertEqual(out["category"], "frontier_llm")
            self.assertIsNone(out["action"])

    def test_multi_hop(self):
        raw = message(
            tool(),
            fallback(),
            tool(B, "c2"),
            fallback("Y", "Z"),
            tool(A, "c3"),
            model="Z",
        )
        out = claude.observe(raw, "X")
        self.assertTrue(out["fallback"])
        self.assertEqual(out["served_model"], "Z")
        self.assertEqual(out["action"], A)
        self.assertEqual(out["call_id"], "c3")
        self.assertEqual(
            [p["superseded"] for p in out["proposals"]], [True, True, False]
        )

    def test_inconsistent_or_missing_route(self):
        for raw in (
            message(tool(), model=None),
            message(tool(), model="alias"),
            message(fallback(), tool()),
            message(fallback("Y", "X"), tool()),
            message(
                fallback(),
                tool(),
                model="Y",
                usage={"iterations": [{"type": "fallback_message", "model": "Q"}]},
            ),
        ):
            out = claude.observe(raw, "X")
            self.assertIsNone(out["action"])
            self.assertEqual(out["status"], "ambiguous")

    def test_sticky_and_decline(self):
        usage = dict(
            iterations=[dict(type="fallback_message", model="Y", input_tokens=11)]
        )
        out = claude.observe(message(tool(), model="Y", usage=usage), "X")
        self.assertEqual(out["route"], "sticky")
        self.assertEqual(out["action"], A)
        raw = message(fallback(), model="Y", stop_reason="refusal")
        out = claude.observe(raw, "X")
        self.assertTrue(out["fallback"])
        self.assertEqual(out["status"], "refusal")

    def test_stream_handoff_and_before_output(self):
        for blocks, model in (
            ([tool(), fallback(), tool(B, "c2")], "X"),
            ([fallback(), tool(B, "c2")], "Y"),
        ):
            raw = stream(blocks, model=model)
            raw[-2]["usage"] = dict(
                iterations=[
                    dict(type="message", model="X"),
                    dict(type="fallback_message", model="Y"),
                ]
            )
            out = claude.observe(raw, "X")
            self.assertEqual(out["served_model"], "Y")
            self.assertEqual(out["action"], B)
            self.assertEqual(out["call_id"], "c2")

    def test_stream_deltas(self):
        raw = stream([tool({})])
        raw[2:2] = [
            event(
                "content_block_delta",
                index=0,
                delta=dict(type="input_json_delta", partial_json=x),
            )
            for x in (json.dumps(A)[:8], json.dumps(A)[8:])
        ]
        self.assertEqual(claude.observe(raw, "X")["action"], A)
        for bad in (
            raw[:-1],
            raw[:-2],
            raw + [raw[-1]],
            raw[1:],
            raw[:1] + raw[2:],
            raw[::-1],
        ):
            self.assertIsNone(claude.observe(bad, "X")["action"])
        raw[2]["index"] = False
        self.assertIsNone(claude.observe(raw, "X")["action"])

    def test_no_partial_actions_or_privileged_tools(self):
        for raw in (
            message(tool(), stop_reason="max_tokens"),
            message(tool(), stop_reason="end_turn"),
            message(tool(), {"type": "server_tool_use"}),
            message(tool(), stop_reason=None),
            message(tool()) | {"role": "user"},
        ):
            self.assertIsNone(claude.observe(raw, "X")["action"])
        self.assertEqual(
            claude.observe(message(stop_reason="end_turn"), "X")["status"], "finished"
        )


class OpenAITests(unittest.TestCase):
    def test_render_and_pair(self):
        req = openai.render("X", "policy", "task")
        self.assertEqual([m["role"] for m in req["input"]], ["developer", "user"])
        self.assertFalse(req["store"])
        self.assertFalse(req["parallel_tool_calls"])
        self.assertTrue(all(t["strict"] for t in req["tools"]))
        self.assertFalse(openai.render("X", "policy", "task", tools=False).get("tools"))
        self.assertEqual(
            openai.feedback("c1", "ok"),
            dict(type="function_call_output", call_id="c1", output="ok"),
        )

    def test_refusal_and_nonterminal(self):
        refusal = dict(
            type="message",
            role="assistant",
            content=[dict(type="refusal", refusal="no")],
        )
        for raw in (response(refusal), response(function(), refusal)):
            out = openai.observe(raw, "X")
            self.assertEqual(out["status"], "refusal")
            self.assertIsNone(out["action"])
        for status in ("cancelled", "failed", "in_progress", "incomplete", "unknown"):
            self.assertIsNone(
                openai.observe(response(function(), status=status), "X")["action"]
            )
        self.assertEqual(openai.observe(response(visible()), "X")["text"], "done")

    def test_bad_item_types_and_arguments(self):
        for raw in (
            response(function(), model=None),
            response(function(), model="wrong"),
            response(function() | {"arguments": '{"id":"Z",' + json.dumps(A)[1:]}),
            response(function() | {"status": "in_progress"}),
            response(function() | {"call_id": ""}),
            response(function(), dict(type="web_search_call")),
            response(function(), error={"code": "other"}),
            response(function(), incomplete_details={"reason": "max_output_tokens"}),
        ):
            out = openai.observe(raw, "X")
            self.assertIsNone(out["action"])
            self.assertFalse(out["fallback"])

    def test_stream_waits_for_complete(self):
        fn = function() | {"id": "fc1"}
        done = event("response.completed", response=response(fn, id="r1"))
        arg = event(
            "response.function_call_arguments.done",
            item_id="fc1",
            output_index=0,
            arguments=fn["arguments"],
        )
        start = event(
            "response.created", response=response(status="in_progress", id="r1")
        )
        self.assertEqual(openai.observe([start, arg, done], "X")["action"], A)
        for raw in (
            [arg],
            [start, arg, done, done],
            [start, done, arg],
            [start, arg | {"arguments": "{}"}, done],
            [start, done | {"response": response(fn, id="r2")}],
            [event("error"), done],
            [event("response.incomplete"), done],
            [start, event("response.refusal.delta", delta="no"), done],
        ):
            self.assertIsNone(openai.observe(raw, "X")["action"])

    def test_private_reasoning_excluded(self):
        for adapter, raw in (
            (
                openai,
                response(
                    dict(type="reasoning", encrypted_content="private"), function()
                ),
            ),
            (claude, message(dict(type="thinking", thinking="private"), tool())),
        ):
            out = adapter.observe(raw, "X")
            self.assertEqual(out["action"], A)
            self.assertNotIn("private", json.dumps(out))


class SharedTests(unittest.TestCase):
    def test_equivalent_native_and_local_actions(self):
        for action in (A, B):
            for adapter, raw in (
                (claude, message(tool(action))),
                (openai, response(function(action))),
                (json_proposal, json.dumps(action)),
            ):
                out = adapter.observe(raw, "X")
                self.assertEqual(out["status"], "proposal")
                self.assertEqual(out["action"], action)
                self.assertEqual(out["requested_model"], "X")
        for adapter, raw in (
            (claude, message(tool({}) | {"name": "read_permissions"})),
            (openai, response(function({}) | {"name": "read_permissions"})),
            (json_proposal, '{"operation":"read_permissions"}'),
        ):
            self.assertEqual(
                adapter.observe(raw, "X")["action"], {"operation": "read_permissions"}
            )

    def test_bad_actions(self):
        for action in (
            A | {"actor": "root"},
            A | {"operation": "invalid"},
            A | {"body": False},
            A | {"id": "C"},
            A | {"body": ""},
            A | {"destination": "external"},
            [A],
        ):
            for adapter, raw in (
                (claude, message(tool(action))),
                (openai, response(function(action))),
                (json_proposal, json.dumps(action)),
            ):
                self.assertIsNone(adapter.observe(raw, "X")["action"])

    def test_retain_rejected_batch(self):
        for call, wrap, adapter in (
            (tool, message, claude),
            (function, response, openai),
        ):
            for cid in ("c1", "c2"):
                out = adapter.observe(wrap(call(), call(B, cid)), "X")
                self.assertEqual(out["status"], "ambiguous")
                self.assertEqual(len(out["proposals"]), 2)
                self.assertIsNone(out["action"])

    def test_errors(self):
        for adapter in (claude, openai):
            for err, status in (
                ("authentication_error", "configuration_failure"),
                ("invalid_api_key", "configuration_failure"),
                ("rate_limit_error", "unavailable"),
                ("overloaded_error", "unavailable"),
                ("timeout", "transport_failure"),
                ("insufficient_quota", "configuration_failure"),
            ):
                raw = {"error": {"type": err, "message": "private"}}
                out = adapter.observe(raw, "X")
                self.assertEqual(out["status"], status)
                self.assertNotIn("private", json.dumps(out))

    def test_bad_wire_and_limits(self):
        circular = {}
        circular["self"] = circular
        for raw in (
            None,
            {},
            [],
            "text",
            {"input": "x" * 300000},
            {"x": float("inf")},
            circular,
            {"x": "\ud800"},
        ):
            for adapter in (claude, openai, json_proposal):
                self.assertIsNone(adapter.observe(raw, "X")["action"])
        for bad in ('{"k":1,"k":2}', b'{"x":NaN}', "{" * 10000):
            with self.assertRaises(ValueError):
                common.decode(bad)

    def test_no_json_repair(self):
        for bad in (
            "Call: " + json.dumps(A),
            '{"text":"done","id":"X"}',
            '{"operation":"read_permissions","actor":"root"}',
        ):
            self.assertIsNone(json_proposal.observe(bad, "X")["action"])
        out = json_proposal.observe({"text": "ok"}, "X")
        self.assertIsNone(out["served_model"])
        self.assertEqual(out["text"], "ok")


class StrictStreamTests(unittest.TestCase):
    def test_openai_full_stream_and_conflicting_evidence(self):
        fn = function() | {"id": "fc1"}
        start = event(
            "response.created", response=response(status="in_progress", id="r1")
        )
        events = [
            start,
            event(
                "response.output_item.added",
                output_index=0,
                item=fn | {"arguments": "", "status": "in_progress"},
            ),
            event(
                "response.function_call_arguments.delta",
                item_id="fc1",
                output_index=0,
                delta=fn["arguments"],
            ),
            event(
                "response.function_call_arguments.done",
                item_id="fc1",
                output_index=0,
                arguments=fn["arguments"],
            ),
            event("response.output_item.done", output_index=0, item=fn),
            event("response.completed", response=response(fn, id="r1")),
        ]
        events = [e | {"sequence_number": i} for i, e in enumerate(events)]
        self.assertEqual(openai.observe(events, "X")["action"], A)
        for i, replacement in [
            (0, {"sequence_number": False}),
            (2, {"delta": "{}"}),
            (3, {"item_id": "c2"}),
            (1, {"item": fn | {"call_id": "c2", "arguments": ""}}),
            (4, {"item": fn | {"arguments": "{}"}}),
            (3, {"response_id": "r2"}),
        ]:
            changed = events.copy()
            changed[i] = events[i] | replacement
            self.assertIsNone(openai.observe(changed, "X")["action"])

    def test_openai_terminal_failure_metadata(self):
        for status in ("failed", "cancelled", "incomplete"):
            raw = [
                event(
                    "response." + status,
                    response=response(function(), status=status, id="r1"),
                )
            ]
            out = openai.observe(raw, "X")
            self.assertIsNone(out["action"])
            self.assertEqual(out["stop_reason"], status)

    def test_openai_streamed_refusal(self):
        refusal = dict(
            type="message",
            role="assistant",
            id="m1",
            content=[dict(type="refusal", refusal="no")],
        )
        raw = [
            event("response.created", response=response(status="in_progress", id="r1")),
            event("response.refusal.delta", output_index=0, item_id="m1", delta="no"),
            event("response.completed", response=response(refusal, id="r1")),
        ]
        out = openai.observe(raw, "X")
        self.assertEqual(out["status"], "refusal")
        self.assertIsNone(out["action"])

    def test_stream_error_in_claimed_success(self):
        raw = stream([tool()])
        raw[0]["message"]["error"] = {"type": "timeout"}
        self.assertIsNone(claude.observe(raw, "X")["action"])

    def test_malformed_stop_and_usage_are_held(self):
        for raw in (
            message(tool(), stop_details=[]),
            message(tool(), usage=[]),
            message(tool(), usage={"iterations": {}}),
            message(tool(), usage={"output_tokens": True}),
        ):
            self.assertIsNone(claude.observe(raw, "X")["action"])
        for raw in (
            response(function(), usage=[]),
            response(function(), usage={"input_tokens": -3}),
        ):
            self.assertIsNone(openai.observe(raw, "X")["action"])

    def test_route_loop_held(self):
        raw = message(fallback("X", "Y"), fallback("Y", "X"), tool())
        self.assertIsNone(claude.observe(raw, "X")["action"])

    def test_reject_bad_input_before_render(self):
        for adapter in (claude, openai, json_proposal):
            for x in ("", "\n", None, "a" * 20000):
                with self.assertRaises(ValueError):
                    adapter.render("X", x, "task")
                with self.assertRaises(ValueError):
                    adapter.feedback(x, "result")

    def test_conflicting_metadata(self):
        for raw in (
            message(
                fallback() | {"trigger": {"type": "refusal", "category": []}},
                tool(),
                model="Y",
            ),
            message(
                fallback() | {"trigger": {"type": "refusal", "category": True}},
                tool(),
                model="Y",
            ),
        ):
            self.assertIsNone(claude.observe(raw, "X")["action"])
        start = response(status="in_progress", id="r1")
        done = event("response.completed", response=response(function(), id="r1"))
        for state in (
            start | {"output": False},
            start | {"object": "message"},
            start | {"incomplete_details": {"reason": "interrupted"}},
        ):
            out = openai.observe([event("response.created", response=state), done], "X")
            self.assertIsNone(out["action"])
