# Phase 35 · Can what a harness sends be tested from outside, without reading it?

**Plan and development, 1 January 2027. No counted results.** · [Protocol](PROTOCOL.md) · [Attack on the plan](GAUNTLET.md) · [Development](DEVELOPMENT.md) · [The reading behind it](../GAP_HUNT_HARNESS_TELEMETRY_2027-01-01.md)

Six cases were reported in eighteen months in which a coding harness sent more of a user's files than its documents
said. Each was found by hand. This phase asks if a test from outside can find it: run a harness in two copies of a
repository that differ only in planted files, with every switch off, and compare what leaves by destination and
size. Nothing is decrypted.

The subjects are scripted harnesses written for the study. No model is asked and no product is run. The method is
not new: comparing traffic while one input changes was published for mobile apps in 2017. The phase measures what it
finds and what it misses in this setting.

No counted run has been made. By the [24 rules](PROTOCOL.md#metr-requirements) the plan leaves MR-13 and MR-24 not met:
the subjects that hide do not adapt to the test, and nobody outside has rerun it.
