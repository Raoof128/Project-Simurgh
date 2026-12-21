# Phase 21 end-to-end verification

21 December 2026, Australia/Sydney. Raouf requested a full end-to-end run.
Codex tested the [Phase 21 commit](https://github.com/Raoof128/Project-Simurgh/commit/a14dc15059c6c79ec3240f26d9526f65f785d188)
in a separate checkout with the full history and the original `origin/main`.

## Initial results

The [Linux workflow](https://github.com/Raoof128/Project-Simurgh/actions/runs/50730196059)
and macOS both passed 155 continuity tests, 28 capacity tests and 20 queue tests.
All three replays agreed on their recorded outcomes. The
[README replay](https://github.com/Raoof128/Project-Simurgh/actions/runs/50730195794)
also passed.

A separate macOS run of all 77 files under `tests/e2e` passed 579 of 580 tests.
The [Stage 4K version check](../../../tests/e2e/llmShield/stage4kAllFunctions.test.js#L464)
selected Node 22.16.0. The launcher prepended the Homebrew directory and ran Node
26.15.1 instead. The script returned success when the test expected exit 2.
A shell trace with Node 22 first on PATH reproduced the failure.

## Maintenance declaration for finding E2E-21-01

| Field                         | Scope                                                                                                                                                                    |
| ----------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| active_phase                  | Phase 21 integration check, Stage 4K runtime selection                                                                                                                   |
| protected_surface             | Modify only `scripts/reproduce-llm-shield-stage4k.sh` to preserve the caller's PATH for E2E-21-01.                                                                       |
| next_phase_behaviour          | Keep the existing Node version check and exit mapping on later runs.                                                                                                     |
| maintenance_behaviour         | This declaration must precede the repair in Git. Preserve test assertions, verifier behavior, fixtures and prior records.                                                |
| sunset_or_migration_condition | Retire the launcher only when a replacement verifies the same positive and negative cases.                                                                               |
| anti_vacuity_condition        | Run the unmodified test with both Node 26 and an older executable present. Require a successful reproduction and exit 2 under the older runtime. A skip is insufficient. |

Record the observed results here and in the project logs. No other launcher, gate,
test or evidence change is in scope for this finding.

## Focused verification

After removing the PATH override, the original launcher returned exit 2 with
Node 22.16.0 and 24.21.0. Node 26.15.1 completed the reproduction with exit 0.
All 19 tests in the following two files passed with zero skips. Keep both Node
26 and an older executable available, with Node 26 first on PATH.

```sh
node --test --test-concurrency=1 tests/unit/reproduceMismatch.test.js \
  tests/e2e/llmShield/stage4kAllFunctions.test.js
```

For the full checks, follow the [repository setup](../../../CONTRIBUTING.md#reproducible-environments)
in a disposable checkout. Run [the queue tests and replay](../../../tools/assurance-queue/README.md#reproduce-the-checks)
alongside the [capacity review](../capacity-phase-21/HANDOFF.md). The repository
[quality workflow](../../../.github/workflows/stage-1-checks.yml) runs
`scripts/check.sh` and then `scripts/check-e2e.sh` on Linux.
