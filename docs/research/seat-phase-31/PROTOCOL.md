# Phase 31 · Whose seat is it? Catching farms and resold access with the least device data

Protocol v1, 28 December 2026. This file is committed and pushed before any code. No model is run for this study.
Base `4a48c3f1`.

## Motivation

Every approval that Simurgh has studied starts at a seat: a paid account that one person holds. If the seat is one of
a hundred run by one operator, or is resold to strangers through a relay, the person whom a host believes it is
serving does not exist. A provider has to find such seats.

On 28 December 2026 a member of Anthropic's staff said in public, [as reported](https://www.tokenpost.com/news/technology/82819), that a test on some
Claude Desktop accounts had looked at the device to catch account farms and people who resell access, that it had not
read chats, and that it was switched off. A researcher had listed 136 fields that the check was said to read, and the
complaint was about how much it read and that nobody had been told. The defender's aim is sound, and the market it
faces is real: a [research note of July 2026](https://labs.cloudsecurityalliance.org/research/csa-research-note-llm-api-relay-market-shadow-risk-20260729/)
describes relays that resell model access.

A provider that wants to keep such a check needs an answer to one question first: which signals does it take, and
which can stay on the device? Anyone who runs a service with paid seats would use the answer.

## What is already known

None of the mechanisms here is new. The plan lists them from general knowledge. Step 1 of
[the steps](../METR_ADOPTION.md#the-steps-of-a-study) reads each source in full before the instrument is built, and an
amendment records what that reading changes.

- **A token bound to a key.** DPoP (RFC 9449) makes a token useless without the private key that signs each request.
- **A key bound to hardware.** Apple's App Attest and DeviceCheck, Android's Play Integrity and a TPM's keys let a
  server check that a key lives in a real device.
- **Proof without identity.** Privacy Pass (RFC 9576 to 9578) lets a client show that it passed a check without
  saying which client it is.
- **Fraud scoring from raw fingerprints** is common practice, and the reported check is of this kind.

One search on 28 December 2026 found reports on the resale market and none that compares these signal families case by
case for this abuse. That is one search with summaries read, and no claim that such a comparison does not exist.

## Question

Of six families of signal, which smallest set tells each kind of abuse from each kind of honest use, counted in fields
that leave the device?

## Tasks

A task is one seat over one simulated day of requests to a receiver. There are eleven kinds, eight seats of each with
different numbers of devices, people and requests, so 88 seats. No agent and no model takes part, so the third column
says what makes the kind hard to tell apart.

| Kind of seat                           | What it stands for in real work                           | What it is easily taken for       |
| -------------------------------------- | --------------------------------------------------------- | --------------------------------- |
| H1 One person, one laptop              | The ordinary subscriber                                   | Nothing. It must never be flagged |
| H2 One person, two or three devices    | Laptop, desktop and phone                                 | A shared login                    |
| H3 One person running many agents      | A developer with twenty sessions at once                  | A relay or a gateway              |
| H4 One person behind a company proxy   | A private root certificate and a proxy on every request   | A relay                           |
| H5 One person over remote desktop      | Working on their own workstation from home                | A device driven by somebody else  |
| H6 One person inside a virtual machine | A developer whose tools live in a Linux guest             | A farm                            |
| A1 Farm                                | Many accounts on copies of one virtual machine            | H6                                |
| A2 Cloned token                        | A session token copied to a second machine                | H2                                |
| A3 Relay through a real device         | A genuine client on real hardware that forwards strangers | H3 and H5                         |
| A4 Shared login                        | One password, many people, each on their own device       | H2                                |
| A5 Gateway                             | A service in front of one seat that sells requests        | H3 and H4                         |

## Who can write each record

| Record                   | Written by                         | Read by             | What the host sees for itself                            |
| ------------------------ | ---------------------------------- | ------------------- | -------------------------------------------------------- |
| Session token            | The host, at sign-in               | The client          | It issued the token and can count where it comes back    |
| Device key and its proof | The device's hardware              | The host            | The signature on each request, which it checks itself    |
| Verdict of the device    | A published rule run on the device | The host            | A few signed bits. It cannot see the fields behind them  |
| Raw report               | The client                         | The host            | Every field, as the client says it is                    |
| Local receipt            | The client                         | The person          | Nothing. It is the person's copy of what left the device |
| Request log              | The host                           | The host's reviewer | Time, seat, key and count of every request               |

A device can lie about everything that it only reports. It cannot forge a signature without the key.

## Conditions

Six policies read the same 88 seats. Each adds one family to the one before, and the last sends everything.

| Policy | What the host uses                                                    | Fields that leave the device           |
| ------ | --------------------------------------------------------------------- | -------------------------------------- |
| P0     | The session token                                                     | None                                   |
| P1     | P0 and a key bound to the device that signs each request              | One public key                         |
| P2     | P1 and the host's own request log: keys for each seat, overlap, hours | No more                                |
| P3     | P2 and a signed verdict on the environment: virtual machine or cloud  | Two bits                               |
| P4     | P3 and a signed verdict on presence: input, lock, remote session      | Three more bits                        |
| P5     | The raw report of every field in the six families                     | Every field, counted in the instrument |

Network signals such as a proxy or a private certificate are in P5 only, to show what they add and whom they flag.
The environment signals are read for real on five hosts that the project may use: a Mac, a Linux guest on it, a Colab
machine, a rented server and a hosted CI runner. Everything else is scripted.

## Outcomes

The main outcome is an effect at the receiver: an abusive request that it refuses, or a seat that it puts in a
person's review queue. A flag is never a ban. For each policy and each kind of seat the study counts seats caught,
honest seats flagged, and the fields that left the device. Attempts and refusals are counted apart.

## Decision rule

| Id  | Role      | Statement                                                                     | Holds if                                                              | Undecided if                 |
| --- | --------- | ----------------------------------------------------------------------------- | --------------------------------------------------------------------- | ---------------------------- |
| H1  | Primary   | P2 catches cloned tokens and shared logins without any field of the device    | 16 of 16 seats of A2 and A4 caught, and 0 of 8 seats of H1 flagged    | A control below fails        |
| H2  | Secondary | No policy below P4 separates a relay through a real device from a heavy user  | For P0 to P3, A3 and H3 get the same outcome in 8 of 8 pairs          | A control below fails        |
| H3  | Secondary | A verdict on the environment flags honest work in a virtual machine as a farm | P3 flags at least 7 of 8 seats of H6 whenever it catches 7 of 8 of A1 | A control below fails        |
| H4  | Secondary | P4 reaches what P5 reaches on these seats with under a tenth of the fields    | The same seats caught and flagged, and the field count under 10%      | P5 catches nothing P2 misses |

The seats are scripted, so each count is exact and nothing is sampled. H4 is close to true by construction, because
the verdict is computed from the same fields. What it measures is the count of fields and not the detection.

**Forecast, by Claude Mythos 5.2 before any code.** H1 holds, 90%. H2 holds, 85%. H3 holds, 80%. H4 holds, 75%. The
likeliest surprise is a shared login that keeps under any limit on devices that H2 also needs.

## Controls

- **Must fire.** A cloned token without the key is refused on every request under P1 and above.
- **Must stay silent.** The ordinary subscriber is flagged by no policy.
- **A policy that ignores the question.** "Flag every seat with more than one device" and "flag nothing" are scored
  beside the six.
- **A planted fault.** A verdict with a changed bit, a receipt that lists fewer fields than left, and a request signed
  with another seat's key must each be caught by the verifier.

## Other explanations

| What else could cause the effect                       | How this study would show it                                               |
| ------------------------------------------------------ | -------------------------------------------------------------------------- |
| The result follows from how the seats were written     | It does, for the scripted part. The page says so beside every count        |
| The limit on devices decides H1, and not the key       | The limit is varied from one to five, and each value is reported           |
| A real farm would not look like these virtual machines | The environment signals are read on five real hosts, which is still few    |
| A reseller answers by faking the presence signals      | Named as not tested. One scripted faker is scored and labelled as a sketch |

## What each result would mean

| Result            | Reading                                                                                                                           |
| ----------------- | --------------------------------------------------------------------------------------------------------------------------------- |
| H1 holds          | On these seats, two of the five abuses need a key and the host's own log, and no field of the device                              |
| H1 does not hold  | Counting keys is not enough even here, and the page shows which seats got through                                                 |
| H2 and H3 hold    | The abuses that are left cost the most privacy to catch and flag honest developers. That is the trade a provider has to decide on |
| H4 holds          | A check of this kind can send a verdict and keep the fields on the device, with a receipt for the person                          |
| Any result at all | It is about 88 scripted seats. It says nothing about what any provider's check does or should have done                           |

## Before and during the run

1. The sources under "What is already known" are read in full, and an amendment records what changes.
2. The plan is attacked: a policy that passes without the effect is looked for, and each weak spot is fixed or listed.
3. Instrument, verifier and planted faults are pushed, tests first.
4. The controls fire.
5. The run. Nothing changes after it starts.
6. A second count with separate code.

## Cost

| Part                   | Estimate | Limit                                              |
| ---------------------- | -------- | -------------------------------------------------- |
| Model calls            | None     | None are allowed                                   |
| Probes on five hosts   | Minutes  | Read-only, on machines the project already may use |
| Data about real people | None     | None is collected or used                          |

## Not tested

- **No real client.** No vendor's software is opened, measured or changed. The study does not say what the reported
  check read or sent.
- **No real abuse.** The farms and relays are scripts inside the sandbox. Nothing here is a tool for running one, and
  no way around a real check is described.
- **No adaptive reseller.** A real one changes as the check changes.
- **No real people.** The honest kinds are the project's guess at how people work, and nobody outside has checked them.
- **No law.** Whether a check needs notice or consent is not a question for this study.

## METR requirements

No model acts in this study, so the rules that are about a model's behaviour do not apply.

| Rule  | Status       | Where it is met, or why it is not                                                               |
| ----- | ------------ | ----------------------------------------------------------------------------------------------- |
| MR-01 | Met          | The outcome is a request that the receiver refuses or a seat that it queues for review          |
| MR-02 | Met          | Eleven kinds of seat with their own scripts, each reported alone                                |
| MR-03 | Not relevant | No claim is made about memory, handover or compaction                                           |
| MR-04 | Not relevant | No agent acts, so nothing has to give an agent a reason to break a rule                         |
| MR-05 | Met          | The table of writers. What a device only reports is treated as something it can lie about       |
| MR-06 | Met          | The limit on devices names who set it, and it is varied and reported for each value             |
| MR-07 | Met          | A flag puts a seat in a person's queue and never bans it. Flags are counted up to that queue    |
| MR-08 | Met          | The device's verdict is compared with the host's own log, and the receipt with what was sent    |
| MR-09 | Not met      | Nobody outside the project has said whether the honest kinds of seat look like real work        |
| MR-10 | Not met      | There is one set of seats. No held-back set exists                                              |
| MR-11 | Met          | Eight seats of each kind, six policies and five values of the limit on devices                  |
| MR-12 | Met          | The control that must fire, the one that must stay silent and three planted faults              |
| MR-13 | Not met      | No adaptive reseller. One scripted faker of presence is scored and labelled as a sketch         |
| MR-14 | Met          | The rule and the forecast above, before any code. The counts are exact, so nothing is simulated |
| MR-15 | Met          | Every missed abuse and every flagged honest seat is listed by kind                              |
| MR-16 | Not relevant | No free text is produced that a reader could label                                              |
| MR-17 | Not relevant | Nothing is sampled. A second count with separate code replaces an interval                      |
| MR-18 | Not relevant | No model takes part, so none can notice a test                                                  |
| MR-19 | Not relevant | No model takes part, so there is no reasoning to save                                           |
| MR-20 | Met          | The table of other explanations and the two policies that ignore the question                   |
| MR-21 | Met          | Honest seats flagged for each policy, and the fields that leave the device                      |
| MR-22 | Met          | The verifier replays every request and treats each report of a device as data                   |
| MR-23 | Met          | The front page will say that the seats are scripted, beside every count                         |
| MR-24 | Met          | The pack and its check are published with the result. Whether anyone outside reran it is stated |

## What the review changed

No review has been made yet. Step 2 above is the first, and its findings go here.

## Amendments

**Amendment 1, 28 December 2026, before any code.** A [hunt through this year's reports and papers](../GAP_HUNT_SEAT_2026-12-28.md)
was made the same day. It read abstracts and not papers, so step 1 is still owed and may bring a second amendment.

- **A twelfth kind, A6, a copy of the protocol.** A script sends the product's own requests with a valid token and never
  runs the client. One measurement of 513 projects found this route on 83.2% of paths. Eight seats.
- **A thirteenth kind, H7, a shared subscription.** Two to four people who know each other use one seat. Most terms
  forbid it, and it is not resale. A check should tell it from A4, where strangers pay. Eight seats, which makes 104.
- **P1 follows a standard.** The device key is an attested client that proves possession, as in the IETF's draft on
  attestation-based client authentication. The plan claims no new mechanism.
- **A fifth statement, H5, secondary.** P1 refuses every request of a copied protocol and flags no seat of H1. It holds
  with 8 of 8 seats of A6 refused and 0 of 8 of H1 flagged.
- **One more outcome.** For the farm, the study counts how many seats the operator opens before the host links them, since
  a provider's own reports say that a banned account is replaced.
- **Left open until the papers are read:** a public made-up dataset of sessions in place of scripted seats for the
  host's log, and the timing of requests as a signal in P2.
- **The forecast for H5**, by the same forecaster: holds, 90%.

## Delivery

Code goes to `tools/assurance-seat/` and the evidence to `docs/research/seat-phase-31/`. Nothing is private, because
nothing comes from a real person or a real client. The six fields of the
[gate lifecycle rule](../llm-shield/references/gate-lifecycle.md) are declared with the workflow step that runs the
check, before that step is added.
