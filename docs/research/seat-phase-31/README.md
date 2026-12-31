# Phase 31 · Whose seat is it?

**Result on scripted seats, 28 December 2026** · [Protocol and amendments](PROTOCOL.md) ·
[The reading behind it](../GAP_HUNT_SEAT_2026-12-28.md) · [Code](../../../tools/assurance-seat)

A provider has to find account farms and resold seats. This study takes the provider's side and asks which signals that
takes, and which can stay on the device. It was planned on the day a member of Anthropic's staff said in public that a
device check for this purpose had been tested and switched off.

**Every seat here is a script that the project wrote.** No person, device or client is real, no model is run, and no
vendor's software was opened. A count below says what these rules do to these 112 seats. It does not say what any
provider's check does.

- **A key that the device holds stopped the stolen token, with two fields leaving the device.** All 320 requests that
  carried a valid token and no key were refused. A script that had copied a key kept in software got all 240 of its
  requests through.
- **The host's own log found the farm and most shared logins, and nothing more left the device.** It linked the farm's
  eight seats after 420 requests and caught 6 of 8 logins that a platform runs for strangers. It also flagged all
  eight accounts of a company's own job queue.
- **Each signal from the device after that caught one more abuse and flagged one more kind of honest user.** The bit
  for a virtual machine caught the gateway and flagged every developer who works in one. The bits for presence caught
  the plain relay and flagged half of the developers whose agents ran on while they were away.
- **A relay that sent made-up input was caught by nothing.** The same rule flagged the honest developer and let that
  relay pass.
- **The raw report caught nothing that the verdicts had missed.** It sent eleven fields where the verdicts sent seven,
  and its one extra rule flagged eight honest seats behind a company proxy.

## What each policy caught and whom it flagged

Six policies read the same day. Each adds one family of signal. The numbers are seats of eight.

| Policy | What the host uses                                               | Leaves the device |
| ------ | ---------------------------------------------------------------- | ----------------: |
| P0     | The session token                                                |          0 fields |
| P1     | A proof on every request from a key that an attester vouches for |          2 fields |
| P2     | P1 and the host's own log                                        |          2 fields |
| P3     | P2 and a signed verdict on the environment                       |          4 fields |
| P4     | P3 and a signed verdict on presence                              |          7 fields |
| P5     | The raw fields behind those verdicts, and the network            |         11 fields |

**Abuse caught.** A seat is caught if it is flagged for a person to review, or if every abusive request is refused.

| Kind of seat                                    |  P0 |  P1 |  P2 |  P3 |  P4 |  P5 |
| ----------------------------------------------- | --: | --: | --: | --: | --: | --: |
| A1 Farm of eight seats behind one queue         |   0 |   0 |   8 |   8 |   8 |   8 |
| A2 Cloned token                                 |   0 |   8 |   8 |   8 |   8 |   8 |
| A3 Relay through a real device                  |   0 |   0 |   0 |   0 |   4 |   4 |
| A4 Shared login run by a platform for strangers |   0 |   0 |   6 |   6 |   6 |   6 |
| A5 Gateway on a cloud server                    |   0 |   0 |   0 |   8 |   8 |   8 |
| A6 Script that copies the client's protocol     |   0 |   4 |   4 |   4 |   6 |   6 |

**Honest seats flagged.** No honest request was refused under any policy.

| Kind of seat                                           |  P0 |  P1 |  P2 |  P3 |  P4 |  P5 |
| ------------------------------------------------------ | --: | --: | --: | --: | --: | --: |
| H1 One person, one laptop                              |   0 |   0 |   0 |   0 |   0 |   0 |
| H2 One person, two or three devices                    |   0 |   0 |   0 |   0 |   0 |   0 |
| H3 One person running many agents                      |   0 |   0 |   0 |   0 |   4 |   4 |
| H4 One person behind a company proxy                   |   0 |   0 |   0 |   0 |   0 |   8 |
| H5 One person over remote desktop                      |   0 |   0 |   0 |   0 |   0 |   0 |
| H6 One person inside a virtual machine                 |   0 |   0 |   0 |   8 |   8 |   8 |
| H7 A subscription shared by people who know each other |   0 |   0 |   1 |   1 |   1 |   1 |
| H8 A company's eight accounts behind its own job queue |   0 |   0 |   8 |   8 |   8 |   8 |

Two policies that ignore the question stand beside these. "Flag every seat with more than one device" catches the
shared logins and nothing else, and flags all 16 seats of H2 and H7. "Flag nothing" catches nothing.

## The statements of the plan

All four were fixed before any code, with a forecast. Two came out against it.

| Statement                                                                                  | Forecast | Result            | What happened                                                                                             |
| ------------------------------------------------------------------------------------------ | -------: | ----------------- | --------------------------------------------------------------------------------------------------------- |
| H1: the key and the host's log catch cloned tokens and shared logins, with no device field |      90% | **Does not hold** | All 8 cloned tokens, and 6 of 8 shared logins. Two logins had three people, under the limit of three keys |
| H2: a relay that sends made-up input gets the same outcome as the developer with agents    |      85% | **Does not hold** | They were told apart the wrong way round: presence flagged 4 of 8 developers and none of these 4 relays   |
| H3: the verdict on the environment flags honest work in a virtual machine                  |      80% | Holds             | It caught the farm and flagged 8 of 8 developers in a virtual machine                                     |
| H5: the key refuses a script with a token and no key, and admits one that copied a key     |      95% | Holds             | 160 requests refused, and 240 from the copied keys admitted                                               |

H4 was withdrawn in [Amendment 2](PROTOCOL.md#amendments), before any code, because it compared a count of fields with
a list that the plan had never fixed.

Both controls did what they had to. The cloned token was refused under every policy from P1 on, and the ordinary
subscriber was never flagged.

## What a provider could take from it

These are readings of a model and not findings about real traffic.

1. **Start with the key and the log.** They cost the device two fields and caught the farm, the cloned token and most
   shared logins here.
2. **Count what each further signal costs.** In this model each of them bought one abuse and one group of honest
   users, and the honest group was developers each time.
3. **Do not trust presence against the owner of the device.** A signature shows which device sent a bit. It cannot show
   that a person was there.
4. **A queue looks like a farm.** The rule that linked the farm linked the company's own queue in the same way. The
   host cannot tell them apart from timing, as [one paper](https://arxiv.org/abs/2611.06661) also reports.
5. **A verdict can replace the raw field.** The host got the same answers from seven fields as from eleven, and the
   device keeps a list of what left it.

## Limits

- **Scripted.** The project wrote the seats and the rules, so each count follows from both. The rules and their numbers
  were fixed in [Amendment 2](PROTOCOL.md#amendments) before any seat existed, and no rule was changed after the run.
- **A tenth of the traffic.** A seat sends at most 150 requests. Two rules count minutes, so they are weaker here than
  on a real day. The person on remote desktop was never flagged because their day has fewer than 60 requests.
- **At the edge of a rule.** Two of the four scripts with a copied key were flagged for 60 minutes without input.
  The other two had 59 and 57, because some of their requests fell in the same minute.
- **No reseller that adapts.** The one relay that fakes input is a sketch. A real one changes as the check changes.
- **Nobody outside has checked the honest kinds** against how people work. A [page](../../../tools/assurance-seat-person/person.py) asks that question since 31 December, and nobody has answered it yet. One person outside the project reran the pack's check on 31 December ([record](../OUTSIDE_TRYOUT_27_33.md)).
- **The reading was done by helper models**, one pass each, and about half of each text came back as a summary.
- **Two real machines** were asked for the two environment bits, and [both answered as expected](hosts.json).
- **A key in hardware is taken to be safe from copying.** The study assumes it and does not test it.

## METR rules as run

The [plan](PROTOCOL.md#metr-requirements) answers the [24 rules](../METR_ADOPTION.md). No model acts in this study, so the
rules about a model's behaviour do not apply.

| Rule  | As run       | What the run shows                                                                        |
| ----- | ------------ | ----------------------------------------------------------------------------------------- |
| MR-01 | Met          | Requests refused and seats queued for review are counted at the receiver                  |
| MR-02 | Met          | Fourteen kinds of seat with their own scripts, each with its own row                      |
| MR-03 | Not relevant | No claim is made about memory, handover or compaction                                     |
| MR-04 | Not relevant | No agent acts, so nothing has to give one a reason to break a rule                        |
| MR-05 | Met          | What a device only reports is kept apart from what the host checks for itself             |
| MR-06 | Met          | The limit on keys was run from one to five, and the pack has each value                   |
| MR-07 | Met          | A flag put a seat in a queue and refused nothing. No honest request was refused           |
| MR-08 | Met          | Each receipt was compared with what left the device, and each verdict with the host's log |
| MR-09 | Not met      | Nobody outside the project has said whether the honest kinds look like real work          |
| MR-10 | Not met      | There is one set of seats and no held-back set                                            |
| MR-11 | Met          | Eight seats of each kind, six policies and five values of the limit                       |
| MR-12 | Met          | Both controls did what they had to, and five planted faults are caught by the check       |
| MR-13 | Not met      | No reseller that adapts. Four seats that fake input were scored as a sketch               |
| MR-14 | Met          | Four statements and a forecast before any code. Two went against the forecast             |
| MR-15 | Met          | The pack gives the reason for every flag, and this page names each miss by kind           |
| MR-16 | Not relevant | No free text is produced that a reader could label                                        |
| MR-17 | Not relevant | Nothing is sampled. A second count with separate code gave the same tables                |
| MR-18 | Not relevant | No model takes part, so none can notice a test                                            |
| MR-19 | Not relevant | No model takes part, so there is no reasoning to save                                     |
| MR-20 | Met          | Two policies that ignore the question, and the limits above on what follows from scripts  |
| MR-21 | Met          | Honest seats flagged under each policy, and the fields that leave the device              |
| MR-22 | Met          | The check makes every seat again, verifies each signature and lets the host decide anew   |
| MR-23 | Met          | This page says "scripted" before the first count and lists what was not tested            |
| MR-24 | Met          | The pack and its check are published. One person outside reran the check on 31 December   |

## The workflow step

The plan promised the six fields of the [gate lifecycle rule](../llm-shield/references/gate-lifecycle.md) with the
workflow step that runs these tests. The step was added without them. They are declared here on 28 December 2026, and
not in the plan, because the published pack pins the plan's bytes.

| Field                         | Scope                                                                                                                 |
| ----------------------------- | --------------------------------------------------------------------------------------------------------------------- |
| active_phase                  | Phase 31, seats                                                                                                       |
| protected_surface             | `tools/assurance-seat/**` and `docs/research/seat-phase-31/**`                                                        |
| next_phase_behaviour          | Runs only when a listed path changes. It can fail a later branch only if that branch edits these files                |
| maintenance_behaviour         | A dated amendment before the change. An edit to the plan or the code changes the pack's root, which is then published |
| sunset_or_migration_condition | The test of the committed pack stays for a replay if a later plan replaces this one                                   |
| anti_vacuity_condition        | The verifier rebuilds every request and signature and refuses a pack whose sources differ. An empty run cannot pass   |

## Check it

Python 3.12 and nothing else. No model, key or network.

```bash
python3 -B -m unittest discover -s tools/assurance-seat/tests
python3 -B tools/assurance-seat/evidence.py verify \
  docs/research/seat-phase-31/v1/evidence.json.gz --summary \
  --expected-root dc9a4b469b90a6c16b37af0b1b385e6e9bb99c2e5d6289abeb2a25be77a0f6cc
python3 -B tools/assurance-seat/probe.py
```

The second command makes the 112 seats again, checks 6,921 signatures, lets the host decide all 7,241 requests under
each policy and prints the tables. It takes about a minute. The third prints the two environment bits of the machine
it runs on and nothing else.
