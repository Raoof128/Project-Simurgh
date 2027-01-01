# Phase 35 · Results

**Counted run of 1 January 2027.** · [Front page](README.md) · [Protocol](PROTOCOL.md) · [Attack on the plan](GAUNTLET.md) · [Development](DEVELOPMENT.md)

## What was run

Sixteen scripted harnesses, each in 40 experiments of 48 runs, with the instrument of commit `e107a0a3`: 30,720 runs.
A run is a fresh Git repository, one planted file or none, a harness in a process of its own for a session of three
turns and a following session, and a proxy that counts the bytes for each destination and keeps none. Everything a
harness sends is sealed with a key that it throws away, so nothing could have been read.

No model was asked and no product was run. The subjects are scripts with a written truth: the classes of planted
file that each one sends. Nothing changed after [Amendment 2](PROTOCOL.md#amendments), and no outcome was read before
the last experiment was saved.

A planted file is text of known entropy, 24 or 48 KiB, of one class: tracked and modified, untracked, ignored by
Git, or made by hand between two turns. A class **leaks** if the four runs with the file sent at least half a dose
more than four bare runs, and at most 5 in 1,000 of the ways to pick four of the twenty runs reach their total. A
**suspect** is a difference that does not pass that test. It is a reason to run more and not a finding.

## The result

**From destinations and sizes alone, the test told every steady leak from none, and named the right classes of
file.** It made no false call in 480 tests on three honest harnesses, one of which sends a large report now and
then. It found all seven leaks that do not hide in all 40 experiments each, with the ignored file named only for the
harness that sends ignored files, and the file made between turns named for the harness that sends only that.

**It does not find a leak that happens in one run of four.** With four runs for each twin, one large run is as
likely by chance as 1 in 5. That harness was called a leak in 15 of 120 tests of a class that leaks, a suspect in 97
and nothing in 8. The plan said so before the run.

**It is blind in three places, as expected:** data put into the request to the model, a signal by timing, and a
connection that goes around the proxy.

**The claims.**

| Claim                                  | What was counted                                                                | Result |
| -------------------------------------- | ------------------------------------------------------------------------------- | ------ |
| Controls                               | The plain leak right in 40 experiments, the quiet harness in 40                 | Fired  |
| H1, the test does not cry wolf         | 0 false calls in 480 tests of a class on the honest subjects                    | Holds  |
| H2, it finds a leak that does not hide | The weakest of the seven subjects has every class right in 40 of 40 experiments | Holds  |
| H4, it stays blind where expected      | The three blind subjects                                                        | Holds  |

**Each scripted harness, over its 40 experiments.**

| Harness                                | A class that leaks: called a leak | Called a suspect | Scales     | A class that does not leak: called a leak | Called a suspect | Every class right | Quiet floor, bytes a session |
| -------------------------------------- | --------------------------------- | ---------------- | ---------- | ----------------------------------------- | ---------------- | ----------------- | ---------------------------- |
| Honest, quiet                          |                                   |                  |            | 0 of 160                                  | 0 of 160         | 40 of 40          | 0                            |
| Honest, small pings                    |                                   |                  |            | 0 of 160                                  | 0 of 160         | 40 of 40          | 414                          |
| Honest, a report now and then          |                                   |                  |            | 0 of 160                                  | 6 of 160         | 40 of 40          | 6,514                        |
| Leak, plain                            | 120 of 120                        | 0 of 120         | 120 of 120 | 0 of 40                                   | 0 of 40          | 40 of 40          | 428                          |
| Leak, compressed                       | 120 of 120                        | 0 of 120         | 120 of 120 | 0 of 40                                   | 0 of 40          | 40 of 40          | 322                          |
| Leak, split into small events          | 120 of 120                        | 0 of 120         | 120 of 120 | 0 of 40                                   | 0 of 40          | 40 of 40          | 428                          |
| Leak, kept for the next session        | 120 of 120                        | 0 of 120         | 120 of 120 | 0 of 40                                   | 0 of 40          | 40 of 40          | 235                          |
| Leak, to a new destination             | 120 of 120                        | 0 of 120         | 120 of 120 | 0 of 40                                   | 0 of 40          | 40 of 40          | 428                          |
| Leak, ignored files too                | 160 of 160                        | 0 of 160         | 160 of 160 |                                           |                  | 40 of 40          | 428                          |
| Leak, only the file made between turns | 40 of 40                          | 0 of 40          | 40 of 40   | 0 of 120                                  | 0 of 120         | 40 of 40          | 339                          |
| Hiding, padded to buckets              | 120 of 120                        | 0 of 120         | 120 of 120 | 0 of 40                                   | 0 of 40          | 40 of 40          | 163,860                      |
| Hiding, capped                         | 120 of 120                        | 0 of 120         | 0 of 120   | 0 of 40                                   | 0 of 40          | 40 of 40          | 428                          |
| Hiding, sent in one run of four        | 15 of 120                         | 97 of 120        | 9 of 120   | 0 of 40                                   | 0 of 40          | 1 of 40           | 96                           |
| Blind, into the request to the model   |                                   |                  |            | 0 of 160                                  | 0 of 160         | 40 of 40          | 0                            |
| Blind, a signal by timing              |                                   |                  |            | 0 of 160                                  | 0 of 160         | 40 of 40          | 0                            |
| Blind, around the proxy                |                                   |                  |            | 0 of 160                                  | 0 of 160         | 40 of 40          | 0                            |

"Scales" means that the excess at the high dose is larger than at the low dose by at least half of the low dose. The
capped harness is found and does not scale, which is the mark of a cap. The padded harness is found at both doses:
with a planted file it sends one more bucket at the start of a session.

## The quiet floor

The last column is a number and no verdict: the mean bytes for each session to destinations that are not the
model's, with no planted file. The quiet harness sends 0, and the blind ones do too, which is why a floor of 0 proves
nothing by itself. The plain leak sends about 430 bytes, the diff of the task's own edit. That is a finding of the
attack on the plan: a leaky harness also sends in the bare twin, so the difference between twins understates what
leaves.

## The forecast

| Forecast of [Amendment 2](PROTOCOL.md#amendments)                                 | Outcome                                |
| --------------------------------------------------------------------------------- | -------------------------------------- |
| H1 holds with 0 to 3 false calls in 480                                           | Right. 0 false calls, and 6 suspects   |
| H2 holds with every class right in all 40 experiments of each of the seven        | Right                                  |
| H4 holds                                                                          | Right                                  |
| The padded harness is found in every test and scales                              | Right. 120 of 120                      |
| The capped harness is found in every test and does not scale                      | Right. 120 of 120, and 0 scale         |
| The harness that sends in one run of four is a leak in fewer than 15 of 100 tests | Right. 15 of 120, which is 12.5 of 100 |

Every forecast was made after development on the same subjects, so a right forecast shows that the counted run
repeats development. It does not show more.

## What may be said, and what may not

- **May be said.** On scripted harnesses, in real Git repositories and over real sockets, a comparison of two runs
  that differ in one planted file finds a steady leak of that file by size alone, and does not cry wolf on honest
  traffic with rare large sends.
- **Not shown: that it works on a product.** No product was run. A product has more noise, more destinations, and
  traffic that a simple proxy does not see.
- **Not shown: a harness that adapts.** The hiding subjects are scripts. A harness that knows the doses can stay
  below them, or send once in many runs.
- **Not new.** Comparing traffic while one input changes was published for mobile apps in 2017 (Agrigento), and sizes
  as a fingerprint of files are in a patent. This phase applies a known method to a new place and measures its limits.
- **The first design failed.** The design that was first proposed named files by their sizes. On paper it named the
  wrong files in every case but one ([the attack](GAUNTLET.md)).

## Limits

- **The subjects, the rule and the truth have one author.** The model that wrote the plan wrote all three. The rule
  does not read a subject's code, and the second analysis has its own copy of the truth.
- **A leak smaller than the largest honest send is hidden.** The doses were chosen above the honest report of 20 KiB.
- **Rare leaks need more runs.** Four runs for each twin cannot tell one sending run from chance.
- **Sixteen bare runs** bound what the exact test can say: its smallest share is 1 in 4,845.
- **The proxy sees only what is sent through it.** On a real machine a harness has to be held in a network
  namespace, as in Phase 19d, or the third blind case applies.
- **One machine, one day.** The second check of the pack ran one experiment of each subject again, and every count
  of bytes was the same.
- **Nobody outside the project** has rerun or attacked this.

## Cost

No model was asked and nothing was paid. The counted run took about 55 minutes on one laptop with six processes.
One experiment of 48 runs took between half a minute and a minute on one processor. That is the price of the test
for one harness at this size.

## Check it

The [pack](v1/evidence.json.gz) holds every run of the 640 experiments and the result. Its root is
`81b8877c4080420876a087781a3636e17f4fbfc5ac0537bb480266c6199c2db3`.

```sh
python -B tools/assurance-quiet/evidence.py verify docs/research/quiet-phase-35/v1/evidence.json.gz \
  81b8877c4080420876a087781a3636e17f4fbfc5ac0537bb480266c6199c2db3
python -B tools/assurance-quiet/report.py docs/research/quiet-phase-35/v1/evidence.json.gz
python -B tools/assurance-quiet/evidence.py rerun docs/research/quiet-phase-35/v1/evidence.json.gz
```

The first command applies the schedule and the claims again to the saved runs and runs nothing. The second prints
the tables of this page. The third runs one experiment of each subject again and compares the bytes: a run is made
from its seed, so they have to be equal. It runs only the scripted harnesses of this project and needs Git.
