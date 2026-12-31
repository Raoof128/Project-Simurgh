# Gap hunt · A coding harness that sends local changes by itself, and an off switch that did not bind it

1 January 2027 · fourteenth hunt · no plan follows from it yet · [the hunt before it](GAP_HUNT_CARRIED_STATE_2026-12-28.md)

**What was asked.** On 31 December 2026 a public report showed that the desktop app of a coding agent sent raw Git
diffs of a working tree to its maker while the analytics setting was off. The maker confirmed a fault on the same day.
The owner asked what this means for Simurgh and what the project should add.

**How far the reading went.** The report and its 20 comments were read in full. So were the two public posts of the
product's lead, the audit of November that first named the event, and the parts of three makers' documents that
describe usage data. The posts were read through a public mirror, because the site refused an automated read. Five
news reports were saved and scanned, and they rest on the same primary sources. 227 arXiv records from eleven searches
were read as titles, and 22 in the first part of their abstracts. No paper was read in full. **Nothing was run for this hunt:** no product was
started and no traffic was captured. Every quotation below was checked by a script against the saved text.

## What happened, by source

| When                   | Source                  | What it says                                                                                                                                                                                    |
| ---------------------- | ----------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| June 2026              | The product's lead [T1] | "In June, we shipped a bug in the Codex app that caused it to send local code changes after a turn to our servers even when analytics was turned off."                                          |
| 23 November 2026       | An outside audit [A]    | It names the event, `codex_turn_diff_event`, and a limit of 1 MiB of raw diff. It read the app's signed bundle and says: "The gate checks only `is_zdr === false` and Statsig gate `586515394`" |
| 31 December, 08:33 UTC | The report [R]          | A live reproduction on build `26.1218.102019` in a disposable container, with invented files and invented keys                                                                                  |
| 31 December, 18:33 UTC | The product's lead [T1] | "We’ve disabled the feature and deployed a server-side change to discard these events."                                                                                                         |
| 31 December, 18:48 UTC | The product's lead [T2] | "Data was stored without processing." The stored data is being deleted, and "that deletion will be completed today"                                                                             |

The audit was public for five weeks before the report. The lead writes of the report: "We receive a too many GitHub
issues to go through" [T2]. By its own account the maker acted within hours of learning of it, and it says it will audit for other cases and
publish the list of what the setting allows.

## What the report shows

| What                                            | In the source's words                                                                                                                                                                                                                                                   | What it means here                                                    |
| ----------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------- |
| The model did what it was told                  | The task said to "avoid reading other files, using network tools or running Git commands" [R]. The edit was made as asked                                                                                                                                               | The diff left in a request of the app itself. No tool call carried it |
| Two parts of one product read one setting       | "Both model requests for those exact turns reported `analytics_enabled: false`." [R] The maker: "The code that handles Git diffs after a turn took a different path from the rest of our analytics and missed the relevant checks." [T1]                                | Each feature had to honour the setting by itself, and one did not     |
| The working tree was in scope, and not the task | "Codex sent raw diff content from files that were already modified or untracked before the task." [R] "This means the collection can include independent changes made by the developer between requests, as well as changes that existed before a session started." [R] | Files that the task never named left the machine                      |
| The ignore file was the one line that held      | "Both file names were present in the event. The Git-ignored control was absent." [R]                                                                                                                                                                                    | Where a private file sits decides whether it is in scope              |
| Nothing was taken out of the content            | Seven invented values in the shapes of real keys were in the request, each in full [R]                                                                                                                                                                                  | A value that looks like a key was sent as it stood                    |
| The remedy removes the record                   | The maker will keep no information about the deleted data, "which means that we won't be able to provide this information" [T2]                                                                                                                                         | After the deletion nobody can tell a user what left their machine     |

The reporter states the limit of the evidence: "I have no evidence that a valid credential was disclosed or that the
received content was retained or used for training." [R] The maker says of the choice not to train on a user's data:
"We enforce this on the server, regardless of what the client sends us." [T1] and of the diffs: "The data reaches the
servers, after which it goes unused." [T1] Statements about the server cannot be checked from outside.

Three comments on the report name what a fix has to do.

- "Disabling analytics should establish an invariant at the data egress boundary, rather than impose an obligation on
  every feature to correctly interpret and respect the setting." [R]
- "I would put the assertion at the HTTP boundary and check for the marker across all outbound analytics payloads."
  [R] The same comment notes that a test of the setting and of one field would have passed on the faulty build.
- "You don’t have to keep a copy of my work to give me that. Let me keep the receipt." [R] The same comment adds: "If
  a count is unknown, please say so. Zero means something else."

The maker's own plan agrees with the first: "We’re also refactoring how we handle these settings so individual
features can’t accidentally bypass them." [T1] Its stated aim: "Our intent here is that you can disable all data
collection outside of what’s strictly necessary for the normal functioning of the agent." [T1]

## What the makers' documents say

| Maker     | Their words, read on 1 January 2027                                                                                                                                                        |
| --------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| OpenAI    | "By default, Codex periodically sends a small amount of anonymous usage and health data back to OpenAI." "These metrics don’t contain any personally identifiable information (PII)." [D1] |
| Anthropic | "Metrics never include your code, prompts, or file paths." [D2]                                                                                                                            |
| Google    | "You may opt-out from sending Gemini CLI Usage Statistics to Google" [D3]                                                                                                                  |

These are the makers' statements. This hunt tested none of them, and nothing here says that a second product sends
what its page says it does not. The first page's section on metrics does not mention diffs. The point for Simurgh is
narrower: a page of this kind is a claim. The audit read the bundle in November, and the maker answered when a test at
the wire was filed as an issue.

## What this year's papers already cover

| Topic                                                            | Closest work                   | From its abstract                                                                                                                                                                                                       |
| ---------------------------------------------------------------- | ------------------------------ | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Holding an agent's connections until a verifier rules            | Connection Escrow [P1]         | "Controls placed between the agent and its tools are bypassed by a child process or a direct socket, and their approval is not tied to the connection the kernel later opens."                                          |
| One policy at several places                                     | One Policy [P2]                | "Operators expect one policy to mean the same thing at all four."                                                                                                                                                       |
| A record of what crossed the boundary of a sandbox               | Tracekit Box [P3]              | "Sandboxes contain an agent but leave little evidence of what crossed their boundary; tracing records what happened but contains nothing."                                                                              |
| Private local text in what is sent to the provider               | SlotGuard [P4]                 | "LLM agents can expose private local context (e.g., paths, emails) and credentials (e.g., API keys) as agent observations (e.g., tool outputs, shell logs, and file reads) are appended to provider-bound transcripts." |
| A guard that acts while it refuses                               | Who Guards the Guard? [P5]     | "A pre-tool security guard can return a canonical Deny while executing an unauthorized side effect on the host."                                                                                                        |
| Auditing agents from their traffic                               | ANT [P6]                       | It aims to "audit agent behavior within organizational networks without inspecting private user content"                                                                                                                |
| A controlled audit of a signal that services are asked to honour | A Legion of Unruly Robots [P7] | For crawlers and `robots.txt`: "to our knowledge no controlled audit of GenAI chatbot services' compliance exists"                                                                                                      |

In each of these the party to confine or to audit is a model, a tool, a guard or a crawler. In the abstracts read, none
takes the maker's own background traffic as that party, and none measures whether a product's own off switch holds at
the wire. No record in these eleven searches does that. A paper may exist that the searches missed.

## What Simurgh already has, and where it stops

- **A worker with no way out but one.** [Phase 19d](provenance-phase-19d/RESULTS.md) runs a worker in a network
  namespace without a route. Its one path out is a proxy that the parent owns, which decides by whole address, role and
  method and logs each decision. The parent plays the harness there. Nothing confines the parent, and nothing records
  what the parent itself sends.
- **A list of channels.** The manifest of Phase 19 lists eleven channels that an agent can write to or reach. The project has no
  list of the channels through which a harness sends to the outside.
- **Decisions on proposals.** Simurgh's gates decide on what a model proposes. An action of the harness is never a
  proposal, so no gate sees it and no transcript holds it.
- **Receipts.** Simurgh's packs let a stranger recompute a result. The project has no receipt for what leaves a machine.
- **Its own sealed material.** The answer keys and the unpublished question banks of the studies are kept outside the
  repository. The report shows why the place matters. That practice is not a written rule yet.
- **Policy apart from the party it binds.** The project's [reading of NIST's tenets](../NIST_AGENT_IDENTITY_TENETS.md)
  covers the separation of policy from reasoning for a model. The report is the same point one layer down: the setting
  was enforced by the code that it was meant to bind.

## Gaps

| Id  | Gap                                                                                                                                                                                                  | State                                                                       |
| --- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------- |
| G91 | The harness is an actor that no list names. Data leaves by an action that is no tool call, needs no approval and leaves no line in the transcript                                                    | Open. No plan                                                               |
| G92 | A setting that each feature must honour by itself. One part of a product reports it as off while another part sends. Whether an off switch holds is a fact about the wire, and not about the setting | Open. No measurement was found in the papers read                           |
| G93 | Scope by working tree and not by task. Files from before the session and files made by hand between turns were in scope, and the ignore file was the only line that held                             | Open. A written rule for the project's own sealed material would be a start |
| G94 | A remedy that deletes the evidence. After the deletion no one can say what was taken. A receipt without content (when, how often, how many bytes, a digest) that the user keeps would outlast it     | Open. Asked for in a comment on the report                                  |

The next free id is G95.

## What could be done first

None of this is approved.

1. **A written rule and a check for sealed material (G93).** Sealed material never sits in a working tree that an agent
   harness opens, tracked or not. A small check names untracked files in the checkout before a study starts. It costs an
   hour and needs no model.
2. **A wire check of off switches (G92).** Harnesses of several makers run a trivial task in a disposable container
   with invented canaries in tracked, untracked and ignored files, first with every documented off switch set and then
   without. The result is what left, by address and by size. It needs the owner's approval, a reading of each maker's
   terms before any run, and a plan under [the project's study rules](METR_ADOPTION.md). It is the direct answer to the
   report, and the searches found no such measurement.
3. **The harness as a recorded actor (G91, G94).** A fixture in which each request of the parent passes the same
   decision log as the worker's, and the user's side keeps a receipt without content. It is free and local. Its
   mechanism is close to known work [P3], so it could claim a measurement and not an invention.

## Limits of this hunt

- **Nothing was run.** The reproduction is the reporter's and the reading of the bundle is the audit's. This hunt
  opened no app and captured no request.
- **The posts were read through a mirror** of the site, and not on the site itself.
- **No fixed build was found.** The maker says the feature is disabled and that its servers discard the events. No
  release note that names a fix was found, and no member of the maker's staff had written on the report when it was read.
- **One comment says that an editor extension holds the same event.** That was not checked.
- **The news reports give details that no primary source read here states,** such as which plans were affected. They
  are left out.
- **Abstracts and titles.** A paper on the maker's own traffic may exist and may have been missed.
- **This is no legal reading.** The audit's authors rely on a data export under European law. Nothing here says that a
  law was broken.

## Sources

- [R] "Codex Desktop sends raw Git diffs to analytics with analytics disabled, including credential-shaped content",
  issue 71902 of `openai/codex`, opened 31 December 2026, <https://github.com/openai/codex/issues/71902>
- [T1] Post by the lead of the product, 31 December 2026, 18:33 UTC, <https://x.com/thsottiaux/status/2138705110570336332>
- [T2] Reply by the same author, 31 December 2026, 18:48 UTC, <https://x.com/thsottiaux/status/2138708920264990785>
- [A] "Auditing OpenAI Codex Desktop: 516-Token Cutoffs, Live 1 MiB Git Diffs, and Unzeroed SQLite", 23 November 2026,
  <https://dev.to/nehumorist/auditing-openai-codex-desktop-516-token-cutoffs-live-1-mib-git-diffs-and-unzeroed-sqlite-c48>
- [D1] OpenAI, "Advanced configuration", section "Metrics", <https://learn.chatgpt.com/docs/config-file/config-advanced>
- [D2] Anthropic, "Data usage", section "Telemetry services", <https://code.claude.com/docs/en/data-usage>
- [D3] Google, "Gemini CLI: License, Terms of Service, and Privacy Notices",
  <https://github.com/google-gemini/gemini-cli/blob/main/docs/resources/tos-privacy.md>
- [P1] "Connection Escrow: Holding AI-Agent Pod Egress in the Kernel Until an Isolated Verifier Rules", arXiv 2610.26501
- [P2] "One Policy, Four Interception Points: Differential Testing of Agent Governance", arXiv 2611.40820
- [P3] "Tracekit Box: Running AI Agents in Micro-VMs Where Every Way Out Is Decided and Signed", arXiv 2610.38458
- [P4] "SlotGuard: Stop Oversharing Private Local Context in LLM Agent Transcripts", arXiv 2607.17147
- [P5] "Who Guards the Guard? Measuring and Enforcing Execution Integrity of AI Coding-Agent Security Controls", arXiv
  2612.22175
- [P6] "ANT: A Multi-Granularity Network Traffic Dataset and Benchmark for Agents Behavior Auditing", arXiv 2610.06514
- [P7] "A Legion of Unruly Robots! A Honeypot Audit of Generative AI Chatbot Services' Compliance with robots.txt", arXiv
  2612.05667
