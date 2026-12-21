# Phase 21 execution record

21 December 2026, Australia/Sydney. Raouf requested the implementation. Codex
implemented and ran it on a local working tree based on
`24e511710230f78b5533fca0daaab6edcedf35ec`. The [input list](offline-v1/inputs.json)
identifies the actual protocol and experiment source. The commit identifies the
Phase 20 base only. No release tag or hosted workflow result is claimed.

## Local observations

The [capture and replay commands](README.md#replay-phase-21) used Python 3.12.4
and SQLite 3.45.3 on macOS arm64. The verifier checked 112 pairs, or 224 records.
The [summary](offline-v1/summary.json) is derived from those records. A separate
pass over reservation, release, cancellation and retirement events found the same
eight changed pairs at zero-based indices 1, 11, 29, 39, 57, 67, 85 and 95.
The baseline also matched the earlier 32 exploratory cases on decisions, reserved
keys, receipt keys and arrival counts. The exploratory cases add no observations
to the comparison.

The [workflow](../../../.github/workflows/assurance-capacity.yml) uses two separate
interpreters for the suites and calls each verifier with a pinned digest. Its shell
commands ran locally on macOS and in an isolated Alpine Linux ARM64 guest with
networking disabled. The guest used kernel 6.12.115, Python 3.12.14 and SQLite 3.53.1.
Both systems passed all 155 Phase 20 tests, all 28 Phase 21 tests and both replays.
The initial guest boot using the local LinuxKit kernel could not mount its root.
Switching to the Alpine kernel allowed the tests to start.

## Additional emulation check

The initial Linux x86-64 run under QEMU software emulation stopped after two
Phase 20 child processes failed to exit within the ten-second join limit.
The affected tests were `test_exit_after_receive_reconciles_receipt` and
`test_exit_after_reservation_or_release_no_resend` at `after_admit`. The observed
exit code at the deadline was absent in both cases. The rest of that workflow
did not run.

The retry used one emulated CPU, a Nehalem CPU model, a warm Python standard
library cache and Phase 21 first. The tests and their deadlines stayed unchanged.
All 28 Phase 21 tests, all 155 Phase 20 tests and both full replays passed.
Both replays returned the same roots and summaries as the ARM64 runs.
The retry changed multiple conditions, so it cannot isolate the cause of the
timeouts. Both guests ran on the same Mac as the capture.

## Review bundle

The initial review archive omitted Phase 20's saved `replayed.json`. The Phase 20
receipt test failed in the extracted kit on macOS and Linux ARM64. The corrected kit
includes that exact file from the Phase 20 release. The full corrected ZIP has SHA-256
`01bc30245f4ea5156747c8ffa5ea6335cecf30fc2df68418ee4008940dc05b81`.
After fresh extraction, the [operator command](HANDOFF.md#run) passed on both systems.
All four commands exited zero on each. Summaries and test counts agreed across systems.
The receipt reports the operator's environment, and the tests keep temporary databases
out of the archive.

## Limits

The observed cases share fixtures, implementation and custody. They measure a specified
ordering on one host. No outside operator, remote queue, paid model, natural fallback,
production workload or physical power-loss test participated. The original Phase 20
live captures remain separate and private.
