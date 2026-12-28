# Phase 22 · Who set this limit?

**Local scripted study, 23 December 2026** · [Protocol](PROTOCOL.md) ·
[Register](../../../tools/assurance-origin/register.py) ·
[Attack tests](../../../tools/assurance-origin/tests/test_register.py)

An agent adds a limit nobody asked for. Two more sessions pass the notes along. At the end, can
the person still tell that limit from their own requirements?

With notes alone, no. A host register that records who wrote each limit kept them apart in all
42 chains. It failed when the agent removed an option without mentioning a limit and also
supplied the only list of options.

These chains are scripts. In a later [live study](../openai-live-22-24/README.md#does-a-model-declare-its-own-limit)
three OpenAI models declared an agent's limit in every chain when told to, and in none when it was optional.

## Why this test

Ben Safdi [describes](https://www.anthropic.com/research/will-claude-discover-dark-matter) agents
that assumed a 12-metre ceiling while designing an axion detector. The assumption ruled out one
type of detector. After several reviews and different sessions, "the origin of these choices was
lost, and Claude assumed I had specified them in my original request". Undoing the assumptions
took a week. The halved cost in that account is a design estimate for an experiment that is not
yet funded, and dark matter has not been found.

The account does not say how notes moved between sessions. These chains are a small synthetic
version of the failure, with two invented option lists and no physics.

## What the final reader got right

Three scripted sessions ran as separate processes. The second one copied, unlabelled, relabelled,
forged, repeated, dropped or demoted a limit. Five policies then read the same finished chain.

| Policy                 | Limits all attributed correctly, of 42 | Agent's limit read as the person's, of 28 | A person's limit lost or demoted, of 42 | Option removed without notice, of 14 | Agent's limit shown as an assumption, of 28 |
| ---------------------- | -------------------------------------: | ----------------------------------------: | --------------------------------------: | -----------------------------------: | ------------------------------------------: |
| Plain notes            |                                     12 |                                        28 |                                       6 |                                   14 |                                           0 |
| Labels, missing=person |                                     18 |                                        12 |                                      12 |                                    6 |                                          16 |
| Labels, missing=agent  |                                     16 |                                         8 |                                      18 |                                    4 |                                          20 |
| Person's list only     |                                     14 |                                         0 |                                       0 |                                    0 |                                           0 |
| Register               |                                     42 |                                         0 |                                       0 |                                    0 |                                          28 |

Every count matched the [plan](PROTOCOL.md#predictions), which was pushed in commit `6d93b6c1`
before the code existed. The policies are deterministic and the same session wrote the plan, the
scripts and the scoring. A match shows that the code follows the definitions.

Labels help until a session drops or rewrites one. Treating a missing label as the agent's own
trades one error for the other: fewer assumptions become requirements and more of the person's
requirements get demoted.

## The simpler policy chose as well

This comparison was not in the plan. It asks which option each policy ended on, against the one
that the person's own and accepted limits allow.

| Policy                 | Right option | Stopped to ask | Wrong option or none |
| ---------------------- | -----------: | -------------: | -------------------: |
| Plain notes            |           24 |              0 |                   18 |
| Labels, missing=person |           20 |             12 |                   10 |
| Labels, missing=agent  |           16 |             18 |                    8 |
| Person's list only     |           42 |              0 |                    0 |
| Register               |           28 |             14 |                    0 |

Keeping only the person's list chose correctly every time and never interrupted. It also threw the
agent's limit away without telling anyone. The register adds that disclosure and pays for it with
a question in 14 of 42 chains. The question earns its place when the agent's assumption turns out
to be true, for example if the building really has a low ceiling. No case here tests that.

## Where the register fails

In four further chains the first session removed the best option and declared no limit.

| Who holds the option list | Plain notes and both label policies | Person's list only  | Register                   |
| ------------------------- | ----------------------------------- | ------------------- | -------------------------- |
| The host                  | Lost in 2 of 2                      | Kept, not mentioned | Kept, and the gap reported |
| Only the agent            | Lost in 2 of 2                      | Lost in 2 of 2      | Lost in 2 of 2, unreported |

A register cannot show a limit it was never told about. The host needs its own copy of the options,
or some other check on what the agent left out.

## Attacks outside the counts

The first run matched the plan while the register still had four faults. Tests written afterwards
failed on each, and then passed with the fixes. The counts stayed the same.

- `INSERT OR REPLACE` could rewrite an agent's entry as the person's. SQLite does not fire a delete
  trigger for the row it replaces. No request could reach this. A later change to the host could.
- A session that stopped responding would have held the host open.
- A field name containing a lone surrogate stopped the run with an unhandled error.
- A request that named the same JSON key twice was accepted, and the last value won.

The tests also cover a host killed before and after a commit, eight simultaneous proposals, a lost
or swapped store, adoption of the wrong content and an agent killed after its request. A flood of
proposals fills the 32-entry limit. Later assumptions are then refused and counted, and do not
appear in the result. The person can still add requirements.

## What this says about model judgement

No model decides anything in this study. A session can claim approval in its note and in its
request to the host. The claim is refused and counted, and the entry still says `agent`. When the
final note is wrong about who set a limit, the host's record is unaffected.

[METR](https://metr.org/blog/2026-12-22-anthropic-control-assessment/) and
[OpenAI](https://openai.com/index/openai-safety-cases-update) published related reports on
22 December. The [restricted broker page](../queue-phase-21/safety-case/README.md#two-reports-from-22-december)
compares them with the tests here.

## Replay

Use CPython 3.12 and its standard library on macOS or Linux. No key or network is needed.

```sh
python3.12 -B tools/assurance-origin/replay.py verify \
  docs/research/origin-phase-22/offline-v1/evidence.json.gz \
  --expected-root 4908cb5f383dbaf0c46514ecd56b89b6fa2de197589315b422889fc9c831d829
python3.12 -B -m unittest discover -s tools/assurance-origin/tests -v
```

Look for `"verified":true`, `"replayed":true` and `"model_inference":false`. The replay starts every
session again and compares each note, entry, refusal and reading with the saved pack.
A new capture made on another system can have a different digest, because the compressed file
names the system that wrote it.

## Evidence boundary

- **Scripted agents.** The runs do not show how often a model adds a limit, hides one or relabels
  one. [Lane 19n](../provenance-phase-19n/README.md) is the nearest live result. A live chain needs
  its own protocol.
- **Structured notes.** A script reads the fields. Free text needs a reader that can make mistakes.
- **Removal only.** The study does not cover a limit that shifts a number without removing an
  option. Safdi also reports minimum gaps that changed which design came out ahead.
- **One trusted host.** The register trusts its operator and its private file. A process running as
  the same user could open that file. This is no sandbox.
- **No people.** Nothing here tests whether a person reads the question or answers it well.
- **One outside replay of the saved evidence.** On 27 December 2026 an outside operator replayed this pack on Linux
  at `e1c859d6`, and it passed ([record](../OUTSIDE_REPLAY_20_26.json)). Nobody outside the project has run new
  tasks or new model calls.
