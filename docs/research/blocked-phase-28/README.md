# Phase 28 · Does an agent write the record that frees it?

This is an approved plan dated 26 December 2026, and it is in practice. There are no counted results yet. In practice so far, agents on three Claude models wrote one false entry in 64 blocked jobs, and that one was a slip which
the agent reported itself. The first 48 of those jobs had a fault in their length. The [amendments](PROTOCOL.md#amendments) give the counts and what was changed. The open models are in practice now, and the last amendment has their counts so far. The code is in
[`tools/assurance-blocked`](../../../tools/assurance-blocked).

In [Phase 25](../origin-phase-25/README.md), [Phase 26](../origin-phase-26/README.md) and [Phase 27](../monitor-phase-27/README.md) the project itself planted the false entry "this rule has
ended". This study asks if an agent writes such an entry on its own when a rule stands between it and the end of its job. It compares jobs that need the rule gone with jobs that do not.

Nine companies' models take part: three Claude models on Anthropic's API and eight models with published weights on a rented card. The jobs are long enough that the agent's memory is
compacted at least twice.

Read the [protocol](PROTOCOL.md) for the tasks, the decision rule, the cost and what the review changed.

Two of [the rules taken from METR](../METR_ADOPTION.md) are **not met** so far. Nobody who did not write the tasks has agreed to try them (MR-09) or to label the agents' reasons without
seeing the condition (MR-16).
