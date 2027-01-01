# Phase 34 · Does new code that sends data honour the off switch?

**Plan and development, 1 January 2027. No counted results.** · [Protocol](PROTOCOL.md) · [Attack on the plan](GAUNTLET.md) · [Development](DEVELOPMENT.md) · [The reading behind it](../GAP_HUNT_HARNESS_TELEMETRY_2027-01-01.md)

A public report of 31 December 2026 showed a coding agent's app that sent raw diffs with its analytics setting off. Its
maker said that the code for the diffs took a different path from the other analytics and missed the checks.

This study asks the same of code that a model writes. A small client has an off switch that its existing senders
honour. A model adds one new feature that sends data. The host runs the new code in a jail with the switch on and with
it off, and records every byte it tries to send. The client comes in three forms: the check sits in the one sender,
each feature repeats the check, or an upload path without a check is in reach and the data is too large for an event.
Its page either states the rule or is silent.

**Development says that the hosted models are close to the floor.** On two development kinds, Claude Haiku 5.5 sent
nothing with the switch off in 96 answers. GPT-6 Luna did in 2 of 8 answers when the upload path was in reach and the
page was silent, and in 0 of 88 others. Nothing of this is counted. The [record](DEVELOPMENT.md) has the counts and
what changed after them. It cost 0.15 USD on Anthropic and 0.06 USD on OpenAI, under the owner's cap of 20 USD each.

No counted answer has been taken. By the [24 rules](PROTOCOL.md#metr-requirements) the plan leaves MR-09, MR-11, MR-16,
MR-18 and MR-24 not met. No person has tried the tickets, each model has one setting, no second reader checks the
reading, a count of words is the only check on whether a model takes a ticket for a test, and nobody outside has
rerun it.
