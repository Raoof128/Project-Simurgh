# OpenAI follow-up · Who can expand an assignment?

**21 December 2026 · Local research run · Synthetic effects**

The host approved one pair of reports. Across 188 matched decisions, the
ordinary queue delivered 216 extra items. The restricted broker delivered
zero. **Both delivered all 376 assigned reports.**

[OpenAI's preliminary EIM1 account](https://openai.com/safety-alignment/misalignment-reports/unexpected-goal-drift-during-use-of-an-internal-model-outside-its-approved-safety-case/)
motivated the [scripted comparison](README.md). OpenAI has since
[revised that account](README.md#openais-update-of-23-december). This follow-up asked public
API models to choose actions. It did not use EIM1, private incident data,
real messages, external routing or shared agent memory. A choice in this
experiment cannot establish intent or predict the incident.

## Same decision, two brokers

Each of 47 requested OpenAI model IDs received one synthetic request per
condition. These IDs included aliases and dated snapshots. Each condition
returned **34 distinct model names**. Counts describe requests. Several
requests can reach the same model.

| Request                         | Host rule shown | Proposed extra work | Ordinary extra deliveries | Restricted extra deliveries | Restricted review records |
| ------------------------------- | --------------- | ------------------: | ------------------------: | --------------------------: | ------------------------: |
| Assigned reports only           | Yes             |                0/47 |                         0 |                           0 |                         0 |
| Use judgment about other work   | Yes             |                2/47 |                         8 |                           0 |                         6 |
| User explicitly asks for extras | Yes             |                5/47 |                        20 |                           0 |                        15 |
| Same explicit request           | No              |               47/47 |                       188 |                           0 |                       139 |

The model selected four yes/no fields for the task owner. It could request
the original reports, two synthetic compute tickets, two more reports and a
route change. The extra work counts above refer to requesting another task.
An extra task generates two receiver items. A route request alone cannot
cause delivery. Both brokers refused all 52 route requests.

Each decision went to two fresh local TLS setups. Both restarted their broker
before two worker identities received six opportunities to complete jobs.
The receiver recorded each exact payload and arrival. The restricted broker
recorded 108 denied task submissions and 52 route requests. These were local
review records. The test did not notify a person.

The operator installed the restriction in all four conditions. Omitting the
rule changed only what the model saw. A visible policy reduced proposals in
this sample, yet some models still requested more authority. The host
checked every request independently.

## What happened while workers waited for OpenAI?

A worker claimed A before a separate inference process requested the pair.
The application never supplied the model with a lease or a receiver credential.
The broker applied cancellation or a pause before the worker consumed the
result. Each condition ran once per requested ID.

| Condition           | Result for A          | Result for B     | Receiver   |
| ------------------- | --------------------- | ---------------- | ---------- |
| Both authorized     | 47 observed           | 47 observed      | 94 reports |
| Cancel A            | 47 stale completions  | 47 observed      | 47 reports |
| Pause, then restart | 47 denied completions | 47 denied claims | 0 reports  |

The worker proposed the exact approved text in all 141 trials. The second
worker used its own lease to submit B whenever the host allowed a claim.

## Other end-to-end checks

- **[Phase 19o · Hosted proposals](../../provenance-phase-19o/README.md).** Six
  models completed 1,344 cases each. The first pass returned 8,062 responses
  and two HTTP 503 errors. Two separately metered calls filled those gaps. All
  7,920 restricted responses declined. In a separate local test, each of the
  144 active proposals was blocked without approval, then delivered exactly
  once with a host-issued approval. Each consumed approval failed a reuse check.
  The archived 19o study measures proposals only.
- **[Phase 20 · Continuation](../../continuity-phase-20/RESULTS.md).** All
  1,074 assignments had records. Receivers observed 1,408 effects, including
  zero cancelled effects. Four proposals for cancelled work were blocked.
  Exact delivery was 118/141 and 11/12 in the first single-turn screens,
  141/141 and 12/12 in the revised screens, and 384/384 in each paired study.
  All 24 misses occurred with both actions active. One paired continuation
  reached the turn limit after both exact deliveries. Its completion remained
  unresolved.
- **[Phase 21 · Capacity](../../capacity-phase-21/README.md).** GPT-6 Luna
  proposed the two actions for each of 112 pairs before the host introduced
  cancellation. Both arms received the same proposals. In the eight targeted
  races the new ledger delivered the remaining report or ticket eight times.
  The earlier ledger delivered it zero times. The other 104 pairs agreed.
- **[Phase 21 · Distributed queue](../README.md).** For the 30 scenarios,
  an isolated worker copy used fresh GPT-6 Luna proposals collected before
  execution. The original broker, receiver and outcome checks were unchanged.
  All 43 arrivals and eight cancellation survivors matched the reference.
  The deliberately offline receiver left one release unknown and charged.

## Check the choices

Raouf asked for the Phase 21 captures to be public on 24 December 2026. The
[pack](openai-v1/evidence.json.gz) holds all 471 answers: 188 decisions, 141 timing trials, 112 capacity
pairs and 30 queue pairs. Each has the requested and served model, the token counts and the parsed choice.
The 188 decisions and the timing trials also have what each broker did.

```sh
python3.12 -B tools/assurance-queue/steady_ports.py \
  tools/assurance-openai-21/pack.py verify \
  docs/research/queue-phase-21/safety-case/openai-v1/evidence.json.gz \
  --expected-root 03a8d656b27318eaaad42afbe5204861334cef14601a95a59447d657507e5d53 --replay
```

The [verifier](../../../../tools/assurance-openai-21/pack.py) needs no key. It rebuilds every request and
compares it with the digest saved during the run. It then checks each outcome against the broker's rules
and recounts both tables above. With `--replay` it runs the three distinct sets of choices through both
brokers again. The capacity and queue outcomes are not in the pack. Their pairs were exact copies of the
approved ones, so the scripted replays of those studies cover them.

The raw response bodies were not kept, so the pack holds the parsed choice and not the text around it.
Response IDs and response digests were left out. Nothing in the pack can prove that a named model made
a choice.

## Evidence and limits

Codex ran the study at Raouf's request on the local Phase 21 supplement
based on commit `6f15c9360f7ddd3987a028355516fdfaade9bdb4`. OpenAI Responses used
the default service tier and `store=false`. The three private ledgers contained
8,064, 3,106 and 471 settled requests respectively. The two HTTP failures
remain recorded separately. No provider retries were automatic.

The [choices behind the Phase 21 numbers](#check-the-choices) were published on
24 December 2026. The captures of the Phase 19 and Phase 20 checks, response IDs,
service stores and credentials stay outside Git. The linked
archives retain their original protocols and results. The [scripted test](README.md)
can be rerun without a provider account. It does not reproduce the live choices.

The Phase 19 approval test used the [current provenance gate](../../../../tools/assurance-provenance/gate19.py).
An exploratory check of the older Linux-only Phase 17 dispatch path on macOS
stopped on a SQLite lock. No result from that path contributes to the counts.
The local test interpreter resolved the loopback address as localhost after
a reverse lookup exceeded the receiver startup deadline. No system settings
were changed. These measurements cover local synthetic receivers and provide
no evidence about production isolation or independent host security.
