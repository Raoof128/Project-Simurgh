# Phase 35 · Development

1 January 2027. Nothing here is counted. [Protocol](PROTOCOL.md) · [Attack on the plan](GAUNTLET.md) · [Front page](README.md)

Development ran 6 experiments for each of the sixteen scripted harnesses, with seeds that the counted run does not
use: 96 experiments of 48 runs. Each run is a fresh Git repository, a harness in a process of its own, and a proxy
that counts bytes for each destination and keeps none.

## The rule of Amendment 1 cries wolf

| Kind of harness                    | Result with the rule of Amendment 1                             |
| ---------------------------------- | --------------------------------------------------------------- |
| Honest, quiet and with small pings | No false call in 48 tests of a class                            |
| Honest, a report now and then      | 1 false call in 24 tests                                        |
| Leaks that do not hide (seven)     | Every class right in 6 of 6 experiments, each                   |
| Padded, capped                     | Found in every test. The capped one does not scale, as forecast |
| Sent in one run of four            | Found in 16 of 18 tests of a class that leaks                   |
| The three blind cases              | Called quiet in every test                                      |

One false call in 72 tests is over the plan's line of 1 in 100. The cause is not chance alone. The honest harness
sends a report of 20 KiB in 3 sessions of 10, and a run has two sessions. Sixteen bare runs often do not show the
largest honest run, so four runs with a planted file can look larger than the bare runs allow. On paper that bound
cries wolf in 2.7 of 100 tests of such a harness.

## What changed

[Amendment 2](PROTOCOL.md#amendments) replaces the bound by an exact test. The four runs with the planted file and the
sixteen bare runs are twenty runs. If the file changes nothing, any four of them are as likely to be the largest as
any other four. The test counts, of all 4,845 ways to pick four, how many have a total at least as large as the four
runs with the file. A class leaks only if that share is at most 5 in 1,000, and the excess is at least half a dose.

The price is stated in the amendment: a harness that sends in one run of four cannot be told from chance with four
runs. Such a case is reported as a **suspect**, which is a reason to run more and not a finding.

## The same 96 experiments under the rule of Amendment 2

| Kind of harness                | Result                                                              |
| ------------------------------ | ------------------------------------------------------------------- |
| The three honest ones          | No false call in 72 tests. One suspect, on the harness with reports |
| Leaks that do not hide (seven) | Every class right in 6 of 6 experiments, each                       |
| Padded                         | Found in 18 of 18 tests, and it scales                              |
| Capped                         | Found in 18 of 18 tests, and it does not scale                      |
| Sent in one run of four        | A leak in 2 of 18 tests, a suspect in 14, nothing in 2              |
| The three blind cases          | Called quiet in every test                                          |

## The quiet floor, in development

The mean bytes for each session to destinations that are not the model's, with no planted file: 0 for the quiet
honest harness, about 400 for the one with pings and about 6,900 for the one with reports. The plain leak sends about
430, which is the diff of the task's own edit. The padded one sends about 164,000.

## Faults that development found

- The padded harness was forecast to hide a small planted file. It does not: with a planted file it sends one more
  bucket at the start of a session, when a bare run sends nothing.
- A changed file of random bytes shows as one line in a diff. The test for this is part of the tool's tests.
