# Farms and resold seats: what 2026 says, read against Simurgh

**28 December 2026** · [Phase 31 plan](seat-phase-31/PROTOCOL.md) · [Earlier hunts](GAP_HUNT_LAB_2026-12-28.md)

The owner asked for a hunt on one question before Phase 31 is built: what do this year's reports and papers say about
account farms and resold access to models, and what is missing? The hunt takes the provider's side.

**The short answer.** The abuse is large and documented by the labs themselves. Research has measured the resale
market from the buyer's side and has started to find coordinated accounts from timing alone. Nobody in this reading
compares the signals a provider could use by what each one catches, whom it wrongly flags and how much of the
device it reads. That comparison is what Phase 31 plans.

## What was read, and how far

| Kind                                    | Count | How it was read                                                                            |
| --------------------------------------- | ----: | ------------------------------------------------------------------------------------------ |
| Anthropic reports of 2026               |     3 | The parts on access, proxies and defences, from the copies in the owner's research archive |
| arXiv records of 2026                   |   259 | Titles of all. Abstracts of 22. No paper was read in full                                  |
| Standards and vendor pages              |     5 | Search summaries only. No page was opened                                                  |
| News on the device check of 28 December |     6 | Search summaries only                                                                      |

Twelve searches of arXiv by keyword gave the 259 records, newest first, for 1 January to 28 December 2026. Every
quotation below was checked by a script as an exact run of words in the saved text. A number from an abstract is the
authors' own report and was not checked against the paper.

## The provider's pain, in its own words

Anthropic published three reports in 2026 that describe the same thing from the inside.

| Report                                                                                   | What it says                                                                                                                                                                      |
| ---------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| [February](https://www.anthropic.com/news/detecting-and-preventing-distillation-attacks) | Three campaigns used about 24,000 fraudulent accounts. Proxy services resell access and run many accounts at once. "When one account is banned, a new one takes its place."       |
| [September](https://www.anthropic.com/threat-intelligence-report-september-2026)         | Proxy services open thousands of accounts with false identities, stolen cards and stolen keys. One lab used a pool of nearly 5,000. Resellers keep and sell what their users send |
| [October](https://www.anthropic.com/news/distillation-defenses)                          | The first safeguards were not enough. The networks grew to "hundreds of thousands of fraudulent accounts" and resold access where the service is not offered                      |

Three points matter for a study.

- **The unit is the operator and not the account.** The September report says that the company works to tie the activity
  to one organisation and does not ban the accounts of a proxy one by one.
- **The abusive traffic is mixed with honest traffic.** A proxy carries real customers and a campaign through the same
  accounts.
- **The people who buy resold access are harmed too.** Their exchanges are saved and sold without their knowledge.

Google's threat team describes the same market for stolen cloud keys, which it calls LLM mixers (search summary).

## What research has measured

| Paper                                                                                             | Finding, as its abstract reports it                                                                                                                    | What it means for a provider                                                        |
| ------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------ | ----------------------------------------------------------------------------------- |
| [2611.33218](https://arxiv.org/abs/2611.33218)                                                    | 513 projects turn chat products into free APIs. "Direct HTTP or WebSocket requests account for 83.2% of paths", and accounts are rotated on 19.1%      | Most of this abuse never runs the real client. It copies the client's protocol      |
| [2611.06661](https://arxiv.org/abs/2611.06661)                                                    | Arrival and completion times alone rank the accounts of a campaign at "0.92 to 1.00 AUC within 20 minutes". Pinning keys evades it, at a cost in speed | A host's own log finds pools of accounts without anything from the device           |
| [2606.03381](https://arxiv.org/abs/2606.03381)                                                    | Defences that assume one client "can be bypassed by basic round-robin query distribution strategies"                                                   | A check for each account alone is not enough                                        |
| [2606.05725](https://arxiv.org/abs/2606.05725)                                                    | A test on windows of traffic against honest traffic reports 0.3% wrong alarms on its fourteen pairs                                                    | Content of requests is a signal too, and Phase 31 does not use it                   |
| [2609.38239](https://arxiv.org/abs/2609.38239)                                                    | A public made-up dataset of sessions with campaigns over many accounts. "the detector is more accurate than the labels used to evaluate it"            | A provider's own labels are the weak part. The dataset could replace scripted seats |
| [2605.01247](https://arxiv.org/abs/2605.01247)                                                    | For seven browsing agents, static fingerprints tell little and typing, scrolling and mouse behaviour tell them apart from people                       | Presence signals carry more than lists of hardware                                  |
| [2603.22822](https://arxiv.org/abs/2603.22822)                                                    | 245 people surveyed and 36 interviewed on sharing a model subscription. Four types of sharing                                                          | Sharing among people who know each other is common and is not resale                |
| [2608.20732](https://arxiv.org/abs/2608.20732)                                                    | 39 reseller endpoints. "37.1% of measured pairs exhibit shared cache reach", in up to seven layers                                                     | Resellers sit on top of each other, so one seat can feed many shops                 |
| [2603.01919](https://arxiv.org/abs/2603.01919)                                                    | 17 shadow APIs used in 187 papers. "identity verification failures in 45.83% of fingerprint tests"                                                     | Buyers often do not get the model they pay for                                      |
| [2610.37086](https://arxiv.org/abs/2610.37086) and [2612.06667](https://arxiv.org/abs/2612.06667) | Tests that tell which model a relay really serves                                                                                                      | The buyer's side is well covered. The provider's side is not                        |
| [2606.12212](https://arxiv.org/abs/2606.12212)                                                    | "282 applications expose exploitable LLM API credentials in network traffic", of 444 iOS apps                                                          | Keys in apps are one source of the stolen access                                    |
| [2603.29063](https://arxiv.org/abs/2603.29063)                                                    | Of 246 Android developers, 89% support a change that cuts fingerprinting, and those who use it support it more                                         | Reading fewer fields is something developers accept                                 |

## Mechanisms that already exist

None was opened. Each is named so that Phase 31 does not present it as new, and each has to be read in full before the
instrument is built.

- **An attested client that proves possession of a key.** The IETF's OAuth working group has a draft on
  attestation-based client authentication, at version 12 in October 2026. It is the closest standard to the second
  policy of Phase 31.
- **A session bound to a device key.** Device Bound Session Credentials is a W3C working draft, and Google reports that
  it shipped to Chrome on Windows in 2026. A stolen session cookie is then useless on another machine.
- **Unlinkable tokens with a rate limit.** The Privacy Pass group has a draft on anonymous rate-limited credentials, and
  an individual draft applies such credentials to bots and AI agents.
- **Hardware attestation bound to an agent's evidence.** [2608.00801](https://arxiv.org/abs/2608.00801) joins the IETF's
  attestation architecture to a signed record of what an agent did, and calls its own result
  "a feasibility demonstration on emulated hardware, not a hardware-rooted guarantee".
  [2603.14283](https://arxiv.org/abs/2603.14283) signs the relation between a request and its answer at the API.

## Where Simurgh stands

| Point from the reading                         | Simurgh today                                                                                                               |
| ---------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------- |
| The person behind a seat may not be one person | Not covered. Every study from Phase 19 to 30 takes the seat as given                                                        |
| Most abuse copies the client's protocol        | Not covered. No lane asks if a request comes from the real client                                                           |
| An operator replaces each banned account       | Not covered. Simurgh's receivers decide one request at a time                                                               |
| Honest heavy users look like relays            | Partly. Simurgh counts allowed work that a check blocks in every study since Phase 27, and has never applied that to a seat |
| Which model a relay serves                     | Reserved earlier as G54 and well covered by others. Not part of Phase 31                                                    |
| Signed evidence that anyone can recompute      | Covered. It is what the packs of Phases 19 to 28 are                                                                        |

## New gaps

| Id  | Gap                                                                                                                                              | Nearest work                                 |
| --- | ------------------------------------------------------------------------------------------------------------------------------------------------ | -------------------------------------------- |
| G83 | **Whose seat it is.** Authority starts at a seat that is taken to be one person's, and nothing checks that                                       | Phase 31 is planned for this                 |
| G84 | **The real client as a boundary.** A request that copies the product's protocol from a script carries a valid token and no proof of where it ran | The IETF draft and 2611.33218                |
| G85 | **Replacement.** Stopping one seat does nothing if the operator opens the next. The outcome to count is seats until the operator is linked       | Anthropic's reports and 2611.06661           |
| G86 | **The cost to honest heavy users.** No paper in this reading counts honest users wrongly flagged beside the fields that a check reads            | 2609.38239 for labels, 2603.29063 for fields |

The next free id is G87.

## What it changes in the Phase 31 plan

[Amendment 1](seat-phase-31/PROTOCOL.md#amendments) takes four changes from this reading and leaves two open until the
papers are read in full.

1. A new abusive kind: a script that copies the client's protocol. It is the commonest route in the one measurement
   there is.
2. A new honest kind: a subscription shared by a few people who know each other. It is against most terms and is not
   resale, and a check should be able to tell the two apart.
3. The second policy follows the shape of the IETF draft, an attested client that proves possession of its key.
4. A new outcome: how many seats an operator can replace before the host links them.
5. Open: taking the public dataset of 2609.38239 in place of scripted seats for the host's log.
6. Open: adding the timing of requests, as in 2611.06661, to the third policy.

## Limits of this hunt

- **Abstracts only.** A finding here is what an abstract says. Step 1 of a study asks for the closest papers in full,
  and that is still owed.
- **Keywords.** A paper that names none of the searched words is not in the 259.
- **Search summaries** stand in for the standards and for Google's report. Their details may be wrong.
- **One company's reports** carry the provider's side. OpenAI's report of February 2026 was found, and the search
  showed nothing in it on this subject.
- **Nothing was run.** No number here comes from Simurgh.
