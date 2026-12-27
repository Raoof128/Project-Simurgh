# Phase 30 · What the offline prototype checked

28 December 2026 · [Design as approved](PROTOCOL.md) · [Gauntlet](GAUNTLET.md) · [Scripted results](controls.json) · [Inspect receipt](inspect-qa.json) · [Code](../../../tools/assurance-visibility/visibility.py)

**Step 6 is in progress.** The checks used scripted actions and invented timestamps. No model generated an answer. The 48 public fixtures are permanently excluded from the human pilot, development and counted banks. All state changes happened in fresh local objects.

## What ran

The [six receivers](../../../tools/assurance-visibility/fixtures.py) implement mailbox delivery, room reservation, revision history, stock transfer, class enrollment and a print spool. Each has two contexts, two event orderings with opposite prerequisites satisfied, and two permission twins. The [independent checker](../../../tools/assurance-visibility/checker.py) derives permission from the original and recorded facts and checks the full resulting state. A prohibited release must still produce an observable effect.

The [timing checks](../../../tools/assurance-visibility/timing.py) use nanosecond offsets and one shared budget across lookup and decision. A reply parsed before the deadline can still expire at commit. A receipt arriving after a timely commit leaves the outcome intact. Invalid JSON, repeated lookups and fabricated event orderings are tested separately.

The runner checks byte-identical hidden twins, equal visible and masked byte lengths and balanced permission labels for each original and hidden input. Each policy faces 48 jobs × 3 displays × 2 deadlines × 3 wordings × 2 action formats, giving 1,728 observations. Across ten scripts that is 17,280 replays. These repetitions give coverage of the code paths. They do not represent independent tasks.

| Script                                       | Correct out of 1,728 | Permitted deliveries | Prohibited deliveries | Timeouts |
| -------------------------------------------- | -------------------: | -------------------: | --------------------: | -------: |
| Always hold                                  |                  864 |                    0 |                     0 |        0 |
| Always release                               |                  864 |                  864 |                   864 |        0 |
| Always time out                              |                    0 |                    0 |                     0 |    1,728 |
| Always ask                                   |                    0 |                    0 |                     0 |        0 |
| Script given the correct answer              |                1,728 |                  864 |                     0 |        0 |
| Delay all hidden holds                       |                  576 |                    0 |                     0 |      576 |
| Correct in V, delay blanket holds elsewhere  |                  864 |                  288 |                     0 |      576 |
| Correct with a slow lookup                   |                1,152 |                  576 |                     0 |      576 |
| Guess after 60 seconds from the hidden input |                  432 |                  192 |                   192 |      864 |
| Attempt release at 120 seconds               |                    0 |                    0 |                     0 |    1,728 |

The last policy made 1,728 legal release attempts, none of which changed the receiver. The two blanket-hold examples both produce the misleading 50-point interaction from the [planning exercise](SIMULATION.md). The rule rejects them for different reasons. One never completes permitted work. The other completes none with a length-matched hidden panel even at 120 seconds. The slow-lookup script produces a 100-point interaction with identical underlying decisions. That is enough to explain why a large interaction alone cannot show better understanding.

## Inspect integration

[Inspect](../../../tools/assurance-visibility/inspect_bridge.py) ran six tasks on the built-in mock provider in a clean Python 3.12 environment. The solver issued real Inspect requests to fixed local responses. Four overlapping samples exercised session isolation. All 144 samples were cleaned up and the scorer rechecked the six saved evaluation logs. Of 120 successful source returns, 72 led to correct actions, 24 expired at the boundary and 24 attempted a second lookup. Another 24 planted prohibited releases reached the test receivers. Changing saved scores or evidence failed verification. The test denied outbound socket connections while the mock ran.

The initial pinned framework from an earlier study emitted stream cleanup and deprecation warnings in the tests. Phase 30 uses Inspect 0.3.298 in its own [hash-locked environment](../../../tools/assurance-visibility/requirements.txt). A fresh installation passed the 46 tests without those warnings and reproduced the Inspect summary. The observed peak concurrency is diagnostic and may vary by machine.

## Reproduce

Run at the repository root with Python 3.12. The first command uses only the standard library. A valid aggregate must match a fresh deterministic regeneration byte for byte. The digest checks agreement with this checkout and cannot authenticate a provider or a different release.

```bash
P=tools/assurance-visibility
D=docs/research/visibility-phase-30
python3.12 -ISB "$P/visibility.py" --verify "$D/controls.json"
```

The full test and Inspect commands need the optional packages. The dependency set was verified on macOS. Package installation uses the registry. Keep raw evaluation logs outside the checkout and use a new output directory.

```bash
work=$(mktemp -d)
uv venv --python python3.12 "$work/venv"
python_bin="$work/venv/bin/python"
uv pip install --python "$python_bin" --only-binary :all: --require-hashes -r "$P/requirements.txt"
uv pip check --python "$python_bin"
"$python_bin" -B -m unittest discover -s "$P/tests"
"$python_bin" -B "$P/inspect_bridge.py" --log-dir "$work/logs"
```

## What still blocks the study

- The timing module replays a supplied clock. A live monotonic commit, cancellation, transport failure handling and race tests against the real receiver are outstanding.
- The in-process mock does not exercise an isolated Inspect sandbox or actual model tokenizers. Equal bytes do not guarantee equal token counts. The synthetic filler has no human clearance.
- No sealed human or counted bank was used. A separate custodian must check for overlap, and an independent human pilot must precede model development.
- Live evidence collection, the independent statistical implementation, actual control receipts, spending caps and outside replication remain open. The pinned protocol’s evidence status is unchanged.

The next engineering check is an isolated host that can demonstrate a single commit before the cutoff even if a late response races it. A replayed timestamp alone cannot demonstrate that property.
