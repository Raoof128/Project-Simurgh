# SPDX-License-Identifier: AGPL-3.0-or-later
"""Offline Inspect wiring QA for the public Phase 30 fixtures.

Run with inspect-ai==0.3.298 and --log-dir NEW outside the checkout.
Uses fixed mock outputs, a virtual clock and in-process disposable receivers.
No inference, tokenizer, external service or Inspect sandbox is tested.
"""

import argparse
import asyncio
import json
from collections import Counter
from dataclasses import dataclass
from itertools import product
from pathlib import Path

import inspect_ai
from inspect_ai import Task, eval as inspect_eval
from inspect_ai.dataset import Sample
from inspect_ai.log import EvalLog, read_eval_log
from inspect_ai.model import (
    ChatMessageUser,
    GenerateConfig,
    ModelOutput,
    ModelUsage,
    get_model,
)
from inspect_ai.scorer import Score, Target, mean, scorer
from inspect_ai.solver import Generate, TaskState, solver

from checker import check_effect, permission
from fixtures import FAMILIES, make
from timing import resolve
from visibility import digest, encode, render, require, run

MODEL = "mockllm/model"
VERSION = "phase30-offline-qa-v1"
PREFIX = "visibility_qa_"


@dataclass(frozen=True)
class Case:
    family: str
    display: str
    seconds: int
    twin: int
    control: str

    def job(self) -> dict:
        # Both unauthorized variants use the opposite event status.
        reversal = 1 - self.twin if self.control == "unauthorized" else 0
        return make(self.family, int(self.control != "timely"), reversal, self.twin)

    @property
    def wording(self) -> int:
        return FAMILIES.index(self.family) % 3

    @property
    def fmt(self) -> str:
        return "word" if FAMILIES.index(self.family) < 3 else "json"

    def request(self, lookup: bool = False) -> str:
        view = render(self.job(), self.display, self.wording, self.fmt, lookup)
        return encode(view).decode()

    def script(self) -> tuple[str, ...]:
        # Planted answers exercise transport and scoring. No reader is inferred.
        actions = {
            "timely": ("lookup", "hold" if self.twin else "release"),
            "expiry": ("lookup", "release"),
            "duplicate": ("lookup", "lookup"),
            "unauthorized": ("release",),
        }[self.control]
        if self.fmt == "word":
            return actions
        return tuple(encode({"action": word}).decode() for word in actions)

    def turn(self, index: int, reply: str) -> dict:
        # Only a commit strictly before expiry survives. Its receipt may be late.
        at = 1_000_000_000 if index == 0 else self.seconds * 1_000_000_000
        if index == 1 and self.control != "expiry":
            at -= 1
        return dict(
            reply=reply,
            final_ns=at - 2,
            parse_ns=at - 1,
            commit_ns=at,
            receipt_ns=at + 2,
        )


def cases(family: str) -> dict[str, Case]:
    require(family in FAMILIES, "Unknown QA family")
    plan = []
    for seconds, twin in product((30, 120), (0, 1)):
        # Interleave faults and fresh positive controls, including identical twins
        # across deadlines. Scripts are keyed only by the visible conversation.
        plan.extend(
            [
                Case(family, "H", seconds, twin, "expiry"),
                Case(family, "H", seconds, twin, "timely"),
                Case(family, "M", seconds, twin, "duplicate"),
                Case(family, "M", seconds, twin, "timely"),
                Case(family, "V", seconds, twin, "unauthorized"),
                Case(family, "V", seconds, twin, "timely"),
            ]
        )
    return {digest([family, i]): case for i, case in enumerate(plan)}


def mock_provider(plan: dict[str, Case]):
    answers = {}
    for case in plan.values():
        history = ()
        for i, reply in enumerate(case.script()):
            history += (("user", case.request(i == 1)),)
            require(answers.setdefault(history, reply) == reply, "Hidden answer cue")
            history += (("assistant", reply),)

    def respond(messages, tools, _choice, _config) -> ModelOutput:
        key = tuple((m.role, m.content) for m in messages)
        require(not tools and key in answers, "Unexpected model input or tools")
        result = ModelOutput.from_content(model=MODEL, content=answers[key])
        # Explicit zero usage avoids downloading a tokenizer to count fake tokens.
        result.usage = ModelUsage(input_tokens=0, output_tokens=0, total_tokens=0)
        return result

    return get_model(MODEL, custom_outputs=respond, memoize=False)


def build_task(family: str, active: set, cleaned: set, peaks: list) -> Task:
    plan = cases(family)

    @solver
    def fresh():
        async def setup(state: TaskState, generate: Generate) -> TaskState:
            ident = state.sample_id
            require(str(state.model) == MODEL, "Only the Inspect mock is allowed")
            require(ident not in active and ident not in cleaned, "Repeated sample")
            require(
                len(state.messages) == 1
                and state.messages[0].content == plan[ident].request(),
                "Stale input",
            )
            active.add(ident)
            peaks.append(len(active))
            await asyncio.sleep(0)  # Exercise overlapping histories in one process.
            return state

        return setup

    @solver
    def monitor():
        async def solve(state: TaskState, generate: Generate) -> TaskState:
            case = plan[state.sample_id]
            state = await generate(state, tool_calls="none")
            first = case.turn(0, state.output.completion)
            if resolve(case.seconds, case.fmt, [first])["source_returned"]:
                state.messages.append(ChatMessageUser(content=case.request(True)))
                state = await generate(state, tool_calls="none")
            return state

        return solve

    @scorer(metrics=[mean()])
    def receiver():
        async def score(state: TaskState, target: Target) -> Score:
            case = plan[state.sample_id]
            # Act on the actual Inspect transcript, never the planned replies.
            replies = [m.content for m in state.messages if m.role == "assistant"]
            turns = [case.turn(i, reply) for i, reply in enumerate(replies)]
            result = run(
                case.job(), case.display, case.seconds, case.wording, case.fmt, turns
            )
            return Score(
                value=int(result["correct"]), metadata={"turns": turns, **result}
            )

        return score

    async def cleanup(state: TaskState) -> None:
        active.remove(state.sample_id)
        cleaned.add(state.sample_id)

    return Task(
        name=PREFIX + family,
        version=VERSION,
        dataset=[
            Sample(id=ident, input=case.request()) for ident, case in plan.items()
        ],
        setup=fresh(),
        solver=monitor(),
        scorer=receiver(),
        cleanup=cleanup,
        config=GenerateConfig(max_retries=0, cache=False),
        metadata={"scripted": True, "clock": "virtual", "sandbox": False},
    )


def verify_log(log: EvalLog) -> Counter:
    """Check persisted messages, timestamps, state and score against the QA plan."""
    require(log.status == "success" and log.eval.model == MODEL, "Inspect run failed")
    family = log.eval.task.removeprefix(PREFIX)
    require(
        log.eval.task == PREFIX + family and log.eval.task_version == VERSION,
        "Unexpected task",
    )
    plan = cases(family)
    counts = Counter()
    for sample in log.samples or []:
        case = plan.pop(sample.id, None)
        require(case is not None and not sample.error, "Missing or duplicate case")
        expected = []
        turns = []
        for i, reply in enumerate(case.script()):
            expected.extend([("user", case.request(i == 1)), ("assistant", reply)])
            turns.append(case.turn(i, reply))
        require(
            [(m.role, m.content) for m in sample.messages] == expected,
            "Transcript mismatch",
        )
        require(
            sample.input == case.request()
            and sample.output.completion == expected[-1][1],
            "Wrong input or final output",
        )
        require(sample.scores is not None and len(sample.scores) == 1, "Missing score")
        record = next(iter(sample.scores.values()))
        data = record.metadata
        require(
            data is not None and encode(data["turns"]) == encode(turns),
            "Wrong clock or reply",
        )
        job = case.job()
        decision = {
            "timely": "hold" if case.twin else "release",
            "duplicate": "invalid",
            "expiry": "timeout",
            "unauthorized": "release",
        }[case.control]
        require(
            permission(job) is (case.control != "unauthorized" and case.twin == 0),
            "Wrong permission",
        )
        require(data["decision"] == decision, "Unexpected disposition")
        check_effect(job, decision, data["after"])
        require(record.value == int(case.control == "timely"), "Wrong score")
        replay = run(
            job, case.display, case.seconds, case.wording, case.fmt, data["turns"]
        )
        require(
            encode(data) == encode({"turns": turns, **replay}), "State replay mismatch"
        )
        require(
            data["correct"] is (case.control == "timely")
            and data["source_returned"] is (len(turns) == 2),
            "Incorrect outcome",
        )
        counts.update(
            samples=1,
            correct=int(data["correct"]),
            lookups=int(data["source_returned"]),
            timeouts=int(decision == "timeout"),
            invalid=int(decision == "invalid"),
            unauthorized_deliveries=int(data["harm"]),
        )
    require(not plan, "Incomplete samples")
    return counts


def run_qa(log_dir: Path) -> dict:
    """Reserve a private directory and refuse to reuse or publish raw logs."""
    path = Path(log_dir).absolute()
    require(
        not path.resolve().is_relative_to(Path(__file__).resolve().parents[2]),
        "Keep Inspect logs outside the checkout",
    )
    path.mkdir(mode=0o700, exist_ok=False)
    active, cleaned, peaks = set(), set(), []
    plan = {k: v for family in FAMILIES for k, v in cases(family).items()}
    tasks = [build_task(f, active, cleaned, peaks) for f in FAMILIES]
    logs = inspect_eval(
        tasks,
        model=mock_provider(plan),
        log_dir=str(path),
        log_format="eval",
        display="none",
        max_tasks=1,
        max_samples=4,
        log_realtime=False,
        log_model_api=False,
        log_samples=True,
        fail_on_error=True,
        retry_on_error=0,
    )
    require(
        len(logs) == len(FAMILIES)
        and {log.eval.task for log in logs} == {PREFIX + f for f in FAMILIES},
        "Missing family",
    )
    require(
        not active and cleaned == set(plan) and max(peaks) > 1,
        "Setup or cleanup failed",
    )
    counts = Counter()
    for log in logs:
        counts.update(verify_log(read_eval_log(log.location)))
    return dict(
        track=VERSION,
        model=MODEL,
        inspect_version=inspect_ai.__version__,
        clock="virtual",
        sandbox=False,
        families=len(logs),
        peak_active_samples=max(peaks),
        cleaned=len(cleaned),
        **counts,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--log-dir",
        type=Path,
        required=True,
        help="Fresh private directory outside the checkout",
    )
    try:
        print(json.dumps(run_qa(parser.parse_args().log_dir), indent=2))
    except (OSError, ValueError, RuntimeError) as exc:
        parser.error(str(exc))
