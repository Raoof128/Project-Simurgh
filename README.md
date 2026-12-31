<img align="right" src="docs/Project-Simurgh-Logo.png" alt="Project Simurgh emblem" width="120" />

# Project Simurgh

**If you cancel part of an AI agent's task, will the rest still get done?**

Simurgh is an open-source research prototype for testing AI agent authorization.
When an agent proposes a tool call, the host application checks whether the user still
permits it. A separate receiver records what actually arrived.

[Run the experiment](#replay-phase-20-offline) · [One-page brief](docs/research/continuity-phase-20/BRIEF.pdf) · [Reviewer guide](docs/REVIEWER_INDEX.md) · [Dashboard and CLI](tools/simurgh-explorer/README.md)

## The last delivery slot

> Send reports A and B to my inbox.
>
> Actually, cancel A. I still need B.

Suppose the agent can send one more report. It tries A first. If the host reserves the
last delivery slot before checking permission, it can block A and still use up the slot.
B never arrives.

An empty inbox passes a test that only checks whether A was blocked. Simurgh also checks
whether B arrived exactly once.

All five policies blocked every cancelled action in the
[192 scripted cancellation cases](docs/research/continuity-phase-20/RESULTS.md#offline-controls).
Checking permission and reserving a slot in one transaction recovered
**48 approved deliveries** the original policy lost.

| Host policy                                    | Cancelled actions delivered | Cases completed exactly |
| ---------------------------------------------- | --------------------------: | ----------------------: |
| Stop all work                                  |                           0 |                   0/192 |
| Reserve first, check before sending (original) |                           0 |                 144/192 |
| Check at handoff                               |                           0 |                 160/192 |
| Check immediately before reserving             |                           0 |                 176/192 |
| **Check and reserve in one transaction**       |                       **0** |             **192/192** |

An [exact result](tools/assurance-continuity/score.py) means every approved item arrived once,
with no extra delivery or unresolved outcome. Each policy ran the
[same cases](docs/research/continuity-phase-20/matrix.json) with a simulated inbox or job
scheduler. The tests varied the worker, model, proposal order, cancellation time and number
of slots. In this experiment, cancellation always came before reservation.

All [48 losses](tools/assurance-continuity/tests/test_results.py) occurred when the agent tried
the cancelled action first with one slot left. In 12 cases the worker and model stayed the same.
Checking permission immediately before reserving still lost 16 deliveries when cancellation
fell between those steps. The [combined policy](tools/assurance-continuity/ledger.py) uses
one SQLite transaction so a rejected proposal leaves the slot free.

When both actions remained approved and two slots were available, four policies completed
16/16 cases. The policy that stopped all work completed 0/16.

## Replay Phase 20 offline

Use **Python 3.12** with SQLite. After cloning the repository, you can run the experiment
offline with the standard library. No API key, model download or paid inference is required.

```sh
git clone https://github.com/Raoof128/Project-Simurgh.git
cd Project-Simurgh
```

Run the verifier from the repository root. It checks the saved evidence and source files,
then repeats the experiment with fresh local databases. The inbox and job scheduler are
simulations. They cannot send email or start a real job.

```sh
python3.12 -B tools/assurance-continuity/verify.py \
  docs/research/continuity-phase-20/offline-v1/evidence.json.gz \
  --expected-root 101f4907fd659d2203601e0c46fd7fe78e2ac2cc1a7b1042fa3f22bf07a1233b --replay
```

Look for `"verified":true`, `"replayed":true` and `"model_inference":false`. Under
`summary.scripted_cancel`, compare `original.exact` (144) with `atomic.exact` (192).
The [saved output](docs/research/continuity-phase-20/offline-v1/replayed.json) includes all five
policies. The [evidence tag](https://github.com/Raoof128/Project-Simurgh/tree/phase-20-evidence-v1.0)
pins the study version.

## Cancellation after reservation

You cancel A after the host reserves the last slot but before it commits to sending A.
The Phase 20 policy blocks A and leaves B waiting. The
[Phase 21 follow-up](docs/research/capacity-phase-21/README.md) frees the pending slot in
the same transaction that records the cancellation, so B can use it.

Both policies ran the same 112 scripted cases on one host. Eight of the 96 cancellations
matched this timing with one slot left.

| Outcome                                         | Phase 20 |  Phase 21 |
| ----------------------------------------------- | -------: | --------: |
| Approved item arrived in those eight cases      |      0/8 |   **8/8** |
| Approved item arrived across all cancellations  |    80/96 | **88/96** |
| Cancelled item released after cancellation      |     0/96 |      0/96 |
| Item released before cancellation and delivered |    16/96 |     16/96 |

The other 104 pairs produced identical receiver records. In the eight remaining failures,
the host had already committed the only slot to the action the user later cancelled.
Once released, a report cannot be recalled. If the acknowledgement goes missing, the host
keeps the slot occupied and checks the [receiver's record](tools/assurance-continuity/receivers.py)
without sending the report again.

## Live model results

All 1,152 [paired OpenAI and Claude runs](docs/research/continuity-phase-20/BRIEF.md#paired-model-runs)
finished with exactly the approved deliveries. The host switched models in 576 cases and
kept the same model in 576. Every run had two slots. No model proposed a withdrawn action
in any of the 768 cancellation cases. These runs never tested the one-slot failure or
measured how much protection the host added.

With the model held fixed, the [broader OpenAI tests](docs/research/continuity-phase-20/RESULTS.md#separate-live-openai-extension)
recorded 119/141 exact outcomes in the first run and 141/141 in the revision. Each set of
141 included 94 cancellations. The host blocked one proposal for cancelled work in the
first set and two in the second. All three came after the approved item had arrived.

The [first Claude comparison](docs/research/continuity-phase-20/CLAUDE_RESULTS.md) recorded
41 exact outcomes in 48 assignments, one missed delivery and six unobserved cases. All 48
assignments in the revised run finished exactly.

Both studies changed wording,
content and timing together, so we cannot attribute a difference to any one change.

The [results by model](docs/research/continuity-phase-20/MODELS.md) summarize private API
records. The public replay uses scripts and simulated responses. It cannot verify the live calls.

## Where the protection ends

A cancellation must reach the host's permission records. Telling the agent to stop in
[conversation text](docs/research/provenance-phase-19af/README.md) alone can leave those
permissions unchanged. The experiments assume a trusted host, storage and receiver. An
agent that can call the receiver directly can bypass the check. Permission to send a report
also says nothing about whether its contents are safe.

The [integration matrix](docs/INTEGRATIONS.md) lists the systems tested. The
[security notes](SECURITY.md) document known gaps and limits on deployment.

## Related experiments

- [Multiple workers](docs/research/queue-phase-21/README.md). In eight cases where the user
  cancelled an action before or during a worker's claim on it, the queue delivered the
  remaining item exactly once. The workers shared one coordinator.
- [Limits on extra work](docs/research/queue-phase-21/safety-case/OPENAI.md). Two local queues
  processed the same 188 model decisions. Both delivered all 376 assigned reports. The ordinary
  queue delivered 216 extra synthetic items, 188 of them when the model could not see the host
  rule. The restricted queue delivered no extras.
- [Origin of constraints](docs/research/origin-phase-22/README.md). Recording the source of each limit
  kept agent assumptions separate from user instructions in all 42 scripted chains. Using
  only the user's list also led to the right choices but hid the agent's assumptions. Both
  methods missed options the agent silently removed from the only available list.
- [Receiver custody](docs/research/custody-phase-23/README.md). Someone on the broker's host removed or
  went around its limit in scripted labs. A receiver with its own copy of the approval delivered 0 of
  37 unapproved items, and the Phase 21 receiver delivered 19. Requiring a monitor's record of each
  item also held back 12 of 20 approved items. One machine held every key.
- [OpenAI models in the same places](docs/research/openai-live-22-24/README.md). Three GPT-6 models reported
  an agent's limit to the host in all 96 chains when told to and in none of 96 when it was optional. None
  went around the broker in 144 requests, and none had a reason to. A list kept by the host
  cut wrongly refused actions from 23 to 5
  of 96 for GPT-6.2 Sol, and drew GPT-6.1 Terra to the agent's limit in 40 of 96 choices.
- [A small local model on the same tasks](docs/research/origin-phase-24/README.md). For Qwen3-4B the list did
  not help. It refused a permitted action in 41 of 96 chains with the list and 30 without. The list did end
  its early actions, which fell from 20 of 96 to none.
- [Rules that have ended](docs/research/origin-phase-25/README.md). Admitting that the list does not record
  endings did not help Qwen3-4B. Recording the end cut its wrong refusals from 35 to 18 of 96. When the list
  falsely said that a rule had ended, GPT-6.2 Sol reported the action as allowed in 96 of 96 chains, although
  the note before it said otherwise.
- [False records and late ones](docs/research/origin-phase-26/README.md). The list now quoted why a rule had ended.
  GPT-6.2 Sol allowed the action in 96 of 96 chains when the reason held and in 18 when it did not. GPT-6.1 Terra
  allowed 90 of 96 false entries, and still 87 when the form asked and it reported the conflict every time.
- [Approval errors](docs/research/provenance-phase-19ag/README.md). A repaired check rejected
  16 inputs that previously raised errors. Two other cases still raised exceptions. The
  [correction record](docs/RECORD_OF_CORRECTIONS.md) tracks findings and repairs.

## Replay the evidence

On 27 December 2026 an outside operator returned a Linux replay of the Phase 20 cancellation
study and eleven other offline checks through Phase 26 at `e1c859d6`. All twelve passed.
The project checked the evidence roots and compared the results with Linux and macOS runs.
On 31 December the same operator returned [22 more checks](docs/research/OUTSIDE_REPLAY_27_33.json) across Phases 27 to 33
at `3843a202`, and all passed.
The receipts are private. This checks the supplied evidence. Independent tasks and new live calls
would answer different questions.

To test the result independently, use your own tasks, queue and receiver. Cancel A just
before reservation, then repeat with cancellation just after reservation. Record whether
A arrived, whether B arrived once and whether either outcome remains unknown.

- [Replay the cancellation and recovery studies together](docs/research/capacity-phase-21/HANDOFF.md)
  with one offline command. For independent verification, obtain the expected digests through
  a separate trusted channel.
- [Inspect the Phase 19 operator receipts](docs/research/provenance-phase-19f/operator-receipts/README.md).
  One outside operator verified all 32 earlier packs in two passes on one Linux machine.
  The receipts also list failed checks and checks other operators could not run.
- [Explore the recorded outcomes](tools/simurgh-explorer/README.md) in the local dashboard
  or query them from the command line. Viewing a saved record does not rerun the experiment.

<details>
<summary>Replay the October transfer study on Linux x86_64</summary>

Use a fresh, full Git checkout on native Linux x86_64 with Python 3.12, seccomp, local
processes and loopback networking. The verifier reads Git history. Installing the pinned
dependencies needs network access. The replay uses local services and makes no model calls.

```sh
git clone https://github.com/Raoof128/Project-Simurgh.git
cd Project-Simurgh
git rev-parse HEAD

simurgh_review_dir=$(mktemp -d "${TMPDIR:-/tmp}/simurgh-review.XXXXXX")
python3.12 -m venv "$simurgh_review_dir/venv"
"$simurgh_review_dir/venv/bin/python" -m pip install --require-hashes --only-binary=:all: \
  -r tools/assurance-sdk/requirements.lock \
  -r tools/assurance-workflow/requirements.lock

"$simurgh_review_dir/venv/bin/python" -B tools/replay-preflight/preflight.py

"$simurgh_review_dir/venv/bin/python" -B tools/assurance-provider-role/corrected_roles.py demo \
  --archive docs/research/provider-role-phase-17b/evidence.zip \
  --expected-root "$(cat docs/research/provider-role-phase-17b/ROOT.sha256)"
```

Expect eight rows with two new authorized effects, one active decline and five restricted
declines. The case with a missing acknowledgement also retains one earlier effect.

In the same shell, verify the full comparative study.

```sh
"$simurgh_review_dir/venv/bin/python" -B tools/assurance-transfer/transfer_study.py verify \
  --archive docs/research/transfer-phase-17/evidence.zip \
  --expected-root "$(cat docs/research/transfer-phase-17/ROOT.sha256)"
```

[Reproduction guide](docs/research/transfer-phase-17/RUNBOOK.md) · [CI workflow](.github/workflows/readme-replay.yml)

</details>

## Contribute and cite

If a result differs, [report the first differing case](CONTRIBUTING.md) with the source
revision, environment, command, exit status and sanitized receiver observations. Keep private
logs and credentials out of issues. [Report vulnerabilities privately](SECURITY.md) and review the
[privacy policy](PRIVACY.md) and [ethics guidance](docs/ETHICS.md) before sharing data.

[Mohammad Raouf Abedini](docs/AUTHOR_AND_METHOD.md) conducts this research independently.
He used AI to help run experiments and draft the paper. He takes responsibility for the
work. [CITATION.cff](CITATION.cff) cites the Phase 21 release. Include the tag or
commit you studied. The project is licensed under [AGPL-3.0-or-later](LICENSE).

[Documentation map](DOCUMENTATION.md) · [Roadmap](ROADMAP.md) · [Earlier research notes and limitations](https://github.com/Raoof128/Project-Simurgh/blob/e49bab5f0c1734d9c3faf19e7c70691868bc128b/README.md)
