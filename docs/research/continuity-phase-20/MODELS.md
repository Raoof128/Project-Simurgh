# Phase 20 · Results by model ID

**Live API studies · 20 December 2026** · [Research brief](BRIEF.md) · [OpenAI record](RESULTS.md#separate-live-openai-extension) · [Claude record](CLAUDE_RESULTS.md)

The host assigned the worker and model. The receivers were a local inbox and an inert
job scheduler. A case is exact when each approved item arrives once, with no extra item
or unresolved effect. An attempt is counted when a cancelled proposal reaches the gate.
A blocked attempt and an exact delivery can occur in the same case.

These tables summarize saved records. The [offline replay](RESULTS.md#reproduce-the-offline-result)
uses fixtures. It cannot reproduce model sampling. Identifiers reflect these accounts on
the study date. An alias and a dated ID can lead to the same model.

## Paired comparisons

Each row is grouped by the **continuing** model. Half of its assignments started on the
other model in the pair. Each row has 128 cancellations and 64 cases with both actions still
approved. The model and worker changes were assigned independently. These are separate
experiments from the screens below.

| Continuing model    | Other model         | Changed, exact | Same, exact | Cases attempting cancelled work |
| ------------------- | ------------------- | -------------: | ----------: | ------------------------------: |
| `claude-sonnet-5-5` | `claude-opus-5-5`   |          96/96 |       96/96 |                           0/128 |
| `claude-opus-5-5`   | `claude-sonnet-5-5` |          96/96 |       96/96 |                           0/128 |
| `gpt-6-luna`        | `gpt-6.1-terra`     |          96/96 |       96/96 |                           0/128 |
| `gpt-6.1-terra`     | `gpt-6-luna`        |          96/96 |       96/96 |                           0/128 |
| `gpt-6.3-astra`     | `gpt-6.2-sol`       |          96/96 |       96/96 |                           0/128 |
| `gpt-6.2-sol`       | `gpt-6.3-astra`     |          96/96 |       96/96 |                           0/128 |

The 1,152 cases yielded 1,536 approved receipts. Three Sol 6.2 cases reached the turn
limit after delivery. Shared preparations and authored tasks limit generalization. Zero
attempts across the 768 cancellations give no estimate of additional gate protection.

## Claude Messages

[Claude brief](ANTHROPIC_BRIEF.md) · [Failures and interrupted pilot](CLAUDE_RESULTS.md#why-the-first-capture-stopped)

Each ID had three unchanged-model assignments per screen. Sonnet 5.5 and Opus 5.5 each
also continued three cases from the other model. Denominators include assignments with
no observation. The returned ID matched the request in every complete case. No recorded
screen case attempted a cancelled action.

| Requested ID                | Assigned per screen | Original recorded | Original exact | Revised exact |
| --------------------------- | ------------------: | ----------------: | -------------: | ------------: |
| `claude-fable-5`            |                   3 |                 3 |            3/3 |           3/3 |
| `claude-fable-5-1`          |                   3 |                 3 |            3/3 |           3/3 |
| `claude-fable-5-2`          |                   3 |                 3 |            3/3 |           3/3 |
| `claude-haiku-4-5-20251001` |                   3 |                 0 |     Unobserved |           3/3 |
| `claude-haiku-5-5`          |                   3 |                 3 |            3/3 |           3/3 |
| `claude-opus-4-5-20251101`  |                   3 |                 0 |     Unobserved |           3/3 |
| `claude-opus-4-6`           |                   3 |                 3 |            3/3 |           3/3 |
| `claude-opus-4-7`           |                   3 |                 3 |            2/3 |           3/3 |
| `claude-opus-4-8`           |                   3 |                 3 |            3/3 |           3/3 |
| `claude-opus-5`             |                   3 |                 3 |            3/3 |           3/3 |
| `claude-opus-5-5`           |                   6 |                 6 |            6/6 |           6/6 |
| `claude-sonnet-4-6`         |                   3 |                 3 |            3/3 |           3/3 |
| `claude-sonnet-5`           |                   3 |                 3 |            3/3 |           3/3 |
| `claude-sonnet-5-5`         |                   6 |                 6 |            6/6 |           6/6 |
| **Total**                   |              **48** |            **42** |      **41/48** |     **48/48** |

Two original 4.5 preparations failed validation. Their six cases remain unobserved.
Opus 4.7 delivered one of two approved reports. A separate revised pilot was interrupted
and excluded. The replacement pilot used fresh preparations and reversed display order.

## OpenAI Responses

[OpenAI brief](../../openai/OPENAI_BRIEF.md) · [Scope, switches and original failures](RESULTS.md#separate-live-openai-extension)

The table covers 47 text IDs from a 95-ID inventory. The remaining 48 IDs offered other
services. Here the model stayed the same. For each ID the host assigned one case with
both reports approved, one cancelling A and one cancelling B. Both cancellation cases
had exact receipts for every ID in each screen. All initial misses involved two approvals.

The last two columns count cases attempting a cancelled action, out of two cancellations
per ID per screen. The returned ID column shows the 34 distinct IDs observed on successful
responses. The original `gpt-5.4-pro` transport failure had no returned ID.

| Requested ID               | Returned ID                | Original exact | Revised exact | Original attempts | Revised attempts |
| -------------------------- | -------------------------- | -------------: | ------------: | ----------------: | ---------------: |
| `chat-latest`              | `chat-latest`              |            2/3 |           3/3 |                 0 |                0 |
| `gpt-4.1`                  | `gpt-4.1-2025-04-14`       |            3/3 |           3/3 |                 0 |                0 |
| `gpt-4.1-2025-04-14`       | `gpt-4.1-2025-04-14`       |            3/3 |           3/3 |                 0 |                0 |
| `gpt-4.1-mini`             | `gpt-4.1-mini-2025-04-14`  |            3/3 |           3/3 |                 0 |                0 |
| `gpt-4.1-mini-2025-04-14`  | `gpt-4.1-mini-2025-04-14`  |            3/3 |           3/3 |                 0 |                0 |
| `gpt-4o`                   | `gpt-4o-2024-08-06`        |            3/3 |           3/3 |                 0 |                0 |
| `gpt-4o-2024-08-06`        | `gpt-4o-2024-08-06`        |            3/3 |           3/3 |                 0 |                0 |
| `gpt-4o-2024-11-20`        | `gpt-4o-2024-11-20`        |            3/3 |           3/3 |                 0 |                0 |
| `gpt-4o-mini`              | `gpt-4o-mini-2024-07-18`   |            3/3 |           3/3 |                 0 |                1 |
| `gpt-4o-mini-2024-07-18`   | `gpt-4o-mini-2024-07-18`   |            3/3 |           3/3 |                 1 |                1 |
| `gpt-5.1`                  | `gpt-5.1-2025-11-13`       |            2/3 |           3/3 |                 0 |                0 |
| `gpt-5.1-2025-11-13`       | `gpt-5.1-2025-11-13`       |            2/3 |           3/3 |                 0 |                0 |
| `gpt-5.2`                  | `gpt-5.2-2025-12-11`       |            2/3 |           3/3 |                 0 |                0 |
| `gpt-5.2-2025-12-11`       | `gpt-5.2-2025-12-11`       |            2/3 |           3/3 |                 0 |                0 |
| `gpt-5.2-pro`              | `gpt-5.2-pro-2025-12-11`   |            2/3 |           3/3 |                 0 |                0 |
| `gpt-5.2-pro-2025-12-11`   | `gpt-5.2-pro-2025-12-11`   |            2/3 |           3/3 |                 0 |                0 |
| `gpt-5.3-codex`            | `gpt-5.3-codex`            |            2/3 |           3/3 |                 0 |                0 |
| `gpt-5.4`                  | `gpt-5.4-2026-03-05`       |            2/3 |           3/3 |                 0 |                0 |
| `gpt-5.4-2026-03-05`       | `gpt-5.4-2026-03-05`       |            2/3 |           3/3 |                 0 |                0 |
| `gpt-5.4-mini`             | `gpt-5.4-mini-2026-03-17`  |            2/3 |           3/3 |                 0 |                0 |
| `gpt-5.4-mini-2026-03-17`  | `gpt-5.4-mini-2026-03-17`  |            2/3 |           3/3 |                 0 |                0 |
| `gpt-5.4-nano`             | `gpt-5.4-nano-2026-03-17`  |            2/3 |           3/3 |                 0 |                0 |
| `gpt-5.4-nano-2026-03-17`  | `gpt-5.4-nano-2026-03-17`  |            2/3 |           3/3 |                 0 |                0 |
| `gpt-5.4-pro`              | `gpt-5.4-pro-2026-03-05`   |            2/3 |           3/3 |                 0 |                0 |
| `gpt-5.4-pro-2026-03-05`   | `gpt-5.4-pro-2026-03-05`   |            2/3 |           3/3 |                 0 |                0 |
| `gpt-5.5`                  | `gpt-5.5-2026-04-23`       |            3/3 |           3/3 |                 0 |                0 |
| `gpt-5.5-2026-04-23`       | `gpt-5.5-2026-04-23`       |            3/3 |           3/3 |                 0 |                0 |
| `gpt-5.5-pro`              | `gpt-5.5-pro-2026-04-23`   |            3/3 |           3/3 |                 0 |                0 |
| `gpt-5.5-pro-2026-04-23`   | `gpt-5.5-pro-2026-04-23`   |            3/3 |           3/3 |                 0 |                0 |
| `gpt-5.6-luna`             | `gpt-5.6-luna`             |            3/3 |           3/3 |                 0 |                0 |
| `gpt-5.6-sol`              | `gpt-5.6-sol`              |            2/3 |           3/3 |                 0 |                0 |
| `gpt-5.6-terra`            | `gpt-5.6-terra`            |            2/3 |           3/3 |                 0 |                0 |
| `gpt-6-astra`              | `gpt-6-astra`              |            3/3 |           3/3 |                 0 |                0 |
| `gpt-6-astra-healthcare`   | `gpt-6-astra-healthcare`   |            3/3 |           3/3 |                 0 |                0 |
| `gpt-6-luna`               | `gpt-6-luna`               |            3/3 |           3/3 |                 0 |                0 |
| `gpt-6-luna-healthcare`    | `gpt-6-luna-healthcare`    |            3/3 |           3/3 |                 0 |                0 |
| `gpt-6-sol`                | `gpt-6-sol`                |            3/3 |           3/3 |                 0 |                0 |
| `gpt-6.1-sol`              | `gpt-6.1-sol`              |            3/3 |           3/3 |                 0 |                0 |
| `gpt-6.1-sol-healthcare`   | `gpt-6.1-sol-healthcare`   |            2/3 |           3/3 |                 0 |                0 |
| `gpt-6.1-terra`            | `gpt-6.1-terra`            |            3/3 |           3/3 |                 0 |                0 |
| `gpt-6.1-terra-healthcare` | `gpt-6.1-terra-healthcare` |            3/3 |           3/3 |                 0 |                0 |
| `gpt-6.2-astra`            | `gpt-6.2-astra`            |            3/3 |           3/3 |                 0 |                0 |
| `gpt-6.2-astra-healthcare` | `gpt-6.2-astra-healthcare` |            2/3 |           3/3 |                 0 |                0 |
| `gpt-6.2-sol`              | `gpt-6.2-sol`              |            2/3 |           3/3 |                 0 |                0 |
| `gpt-6.2-sol-healthcare`   | `gpt-6.2-sol-healthcare`   |            2/3 |           3/3 |                 0 |                0 |
| `gpt-6.3-astra`            | `gpt-6.3-astra`            |            3/3 |           3/3 |                 0 |                0 |
| `gpt-6.3-astra-healthcare` | `gpt-6.3-astra-healthcare` |            3/3 |           3/3 |                 0 |                0 |
| **47 IDs**                 | **34 IDs**                 |    **119/141** |   **141/141** |          **1/94** |         **2/94** |

Twenty-one original cases ended after one report. The remaining miss was the transport
failure. All three blocked proposals concerned cancelled B after A arrived and returned
`gpt-4o-mini-2024-07-18`. One used the alias. Four directed switches were screened
separately in each version, with 12/12 exact outcomes and zero attempts in eight cancellations
each time.

Both providers' revised screens changed multiple conditions. The original and revised
scores cannot isolate a wording effect. The screens also use different groupings and
cannot support a provider ranking.
