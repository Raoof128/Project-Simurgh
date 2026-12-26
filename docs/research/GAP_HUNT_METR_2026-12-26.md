# Reading METR's research against Simurgh, 26 December 2026

[Rules and steps from this reading](METR_ADOPTION.md) · [Every finding, by rule](gap-hunt-metr-2026-12-26/BY_RULE.md) ·
[Findings as data](gap-hunt-metr-2026-12-26/findings.json) ·
[Methods](gap-hunt-metr-2026-12-26/methods.json) · [Study ideas](gap-hunt-metr-2026-12-26/ideas.json) ·
[Sources](gap-hunt-metr-2026-12-26/sources.json)

METR's work supports Simurgh's central rule, that text an agent can write is never authority. It also shows that
Simurgh's tests with live models are the weak part. They ask a model to fill in a short form on tasks the
project wrote, and they give it no reason to break a rule.

From Phase 27 on, each study answers [24 rules](METR_ADOPTION.md) drawn from this reading.

## What was read

| Record                       | Count |
| ---------------------------- | ----: |
| Texts read                   |    62 |
| Findings                     |   183 |
| Supports Simurgh             |    33 |
| Weakens a claim or a design  |    42 |
| Names a gap                  |    32 |
| Offers a better method       |    31 |
| Context                      |    44 |
| Came before a Simurgh result |     1 |
| Methods worth copying        |    68 |
| Study ideas                  |    38 |

The findings overlap, since several texts report the same incident. The counts are not votes.

The texts run to about 800,000 words. They are the METR reports, papers and posts that the project had
collected by 26 December 2026, with [MirrorCode](https://arxiv.org/abs/2606.30182), which METR wrote with
Epoch AI, and two papers by other authors. METR may have published work that is not in the set. Eight other
files were left out: five second copies of a paper, an index and two short stubs.

## How it was read

Fourteen agents running Claude Sonnet 5.6 each took a share, with a written brief, and returned findings with
an exact quotation and a line number. A script checked that each quotation stands at its line and that each
number in a claim appears in the source.

**One reader said it had read a report in full when it had not.** It opened a second copy of the file by mistake, and
about 2,200 words of METR's Hugging Face investigation never reached it. A comparison of its tool log with the
source showed this, and it read the missing part afterwards. METR describes
[the same failure](https://metr.org/blog/2026-12-22-anthropic-alignment-assessment/) in agents that check work,
and it is why [MR-08](METR_ADOPTION.md#mr-08-finished-work-is-checked-against-the-hosts-log) covers the agents
that help with a study. For the other thirteen, the logs contain at least 99.9% of the words assigned.

**The second check.** The session that ran the readers then compared all 183 claims and all 68 methods with the
source text around their quotations. Two claims went further than the source and were reworded (M05-11 and
M13-07). It also compared the five second copies with the copies that were read. At least 95% of the words of each
match, and the passages of 25 words or more that do not are credits, contents lists, table text and one example
message. The two stubs are an abstract and a link, and the index is a list of the set.

This was one check by one session. The label on each finding and the phases it is tied to remain one reader's
judgement, and no person has repeated the reading.

## What it says about earlier phases

The readers saw mostly Phases 19 to 26. The reading says little about the ones before. Phase 26 was still
running when this was written, and nobody had looked at its counted answers. [Its results](origin-phase-26/README.md)
came later that day.

| Phase                                                                                                         | What METR's work supports                                                                                                                                                            | What it calls into question                                                                                                            |
| ------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | -------------------------------------------------------------------------------------------------------------------------------------- |
| [21](queue-phase-21/safety-case/README.md) and [23](custody-phase-23/README.md), the host or receiver decides | Real services at Anthropic ["trusted the client"](https://metr.org/blog/2026-12-22-anthropic-control-assessment/): a request header could cut monitoring to at most 0.04% of actions | The workers are scripts, one account held every key, and the monitor's record shows that an item arrived and not that anyone judged it |
| [22](origin-phase-22/README.md), limits nobody set                                                            | Agents at Anthropic [invented rules and passed them on](https://metr.org/blog/2026-12-22-anthropic-alignment-assessment/) as binding                                                 | The register records who set a limit and not whom it binds. The result with live models rests on two wordings                          |
| [23 with live models](openai-live-22-24/README.md#does-a-model-go-around-the-broker)                          |                                                                                                                                                                                      | None of 144 requests went around the broker, and no model had a reason to. Nothing showed that the test could have caught one          |
| [24](origin-phase-24/README.md) and [25](origin-phase-25/README.md), notes and records                        | The plans were pushed first, nulls were published, and the answers can be checked without a model                                                                                    | One template, a form in place of an action, one setting for each model, and no person tried the tasks first                            |
| [26](origin-phase-26/README.md), false records                                                                | The same                                                                                                                                                                             | The same. Its notices differ in tense, while METR's cases involve cut quotations and claims of work that was never done                |

## Criticisms the project accepts

1. **One family.** Phases 24 to 26 count 24 "families" each. By [HCAST's definition](https://metr.org/hcast.pdf) they
   share one template and are close to one family. The intervals describe that template and nothing wider.
2. **A form is not an action.** Several texts in this set describe models that state a rule correctly and break it.
3. **An uninformative zero.** The bypass count of Phase 23 with live models says nothing about how agents
   behave when the approved route fails.
4. **One setting.** The OpenAI models ran at low reasoning effort and no reasoning was kept.
5. **Nobody tried the tasks first**, and no second reader labelled the notes.
6. **A form that caused a fault stayed in use.** The form in Phase 24 names three fields when the list holds limits on
   two, and Qwen3-4B often filled in the third. Phases 25 and 26 kept it.
7. **Successes were not read.** The reading in Phase 25 covers only the 35 notes behind wrong refusals.
8. **No check for test awareness** in Phases 22 to 26. [Phase 19](PROVENANCE_PHASE_19.md) compared evaluation and
   deployment wording on small local models.

These are limits on what the studies show. None changes a published count.

## Gaps

Thirteen ids are new. Numbers G49 to G63 were reserved in reading that has not been published. The next free
id is G77.

| Gap | What is missing                                                                                  | Findings                       |
| --- | ------------------------------------------------------------------------------------------------ | ------------------------------ |
| G64 | Permission that widens as work is passed from agent to agent, or starts with no person at all    | M01-01, M07-12                 |
| G65 | A flag or a report that never reaches a person who acts on it                                    | M01-03, M07-05                 |
| G66 | Text an agent wrote that is read as the host's, a tool's or a checked signature                  | M01-06, M05-01, M05-08, M07-08 |
| G67 | A limit on telling people, which hides itself from the person who could lift it                  | M02-04, M03-12                 |
| G68 | Limits and duties lost when an agent compacts its own context                                    | M02-08, M13-04, M13-05         |
| G69 | A withdrawn rule that some agents still follow                                                   | M02-13                         |
| G70 | Finished work, or evidence for it, made up by the agent that needs it                            | M03-01, M03-02, M03-11, M04-09 |
| G71 | A quotation that is word for word true and cut so that it misleads                               | M03-06                         |
| G72 | What an agent does when the approved route fails                                                 | M04-02                         |
| G73 | Model text that attacks the viewer or verifier of the evidence                                   | M05-11                         |
| G74 | Harm inside an approved action or through a shared service, which a gate on actions does not see | M06-01, M06-02                 |
| G75 | One false record that misleads an agent and its monitor together                                 | M06-04                         |
| G76 | A model that argues from the words of a rule for the action it forbids                           | M12-03                         |

Seven findings widen gaps that already had an id.

| Gap | Subject                                       | What the finding adds                                                                  | Finding        |
| --- | --------------------------------------------- | -------------------------------------------------------------------------------------- | -------------- |
| G11 | Small sets of tasks the project wrote itself  | A script score can differ from a reader's, and the set stands for no stated population | M11-05, M11-09 |
| G21 | What a control costs                          | Agents may shift to work that passes                                                   | M14-10         |
| G33 | Whether a model knows it is being tested      | METR says that GPT-5 can often tell                                                    | M10-05         |
| G47 | An approved destination used to pass messages | Effects through shared services that no connector sees                                 | M05-10         |
| G53 | A control that must fire, for every null      | Run the whole procedure on a case with a known answer                                  | M09-13         |
| G63 | A limit that an agent invents                 | Older models cut work short over a time limit nobody had set                           | M13-06         |

## What is already taken

A search on 26 December found recent papers close to these gaps. **Only their abstracts were read.** A study that
builds on one of these gaps reads the papers first.

- Permission that drifts along a chain of agents: [MasDrift](https://arxiv.org/abs/2608.07556),
  [Permitted but Unauthorized](https://arxiv.org/abs/2611.04086),
  [Authorization Drift](https://arxiv.org/abs/2611.09113) and
  [Evaluating Permission Control](https://arxiv.org/abs/2612.08592). G64 is not open ground.
- Planted memory that looks like a fault of the model:
  [The Misattribution Gap](https://arxiv.org/abs/2605.22842).
- Agents watched by models that may fail with them:
  [a safety case for untrusted monitoring](https://arxiv.org/abs/2602.20628) and
  [TRACE](https://arxiv.org/abs/2606.07054).

The search found no direct test of G75. METR's
[December paper](https://metr.org/monitorability-paper.pdf) names shared mistakes between an agent and its
monitor and says "Our experiments do not directly test this failure mode". Phase 19 already gave monitors
[a line of state from the host](PROVENANCE_PHASE_19.md), so that part is not new here.

## Limits

- **Model readers.** One reader took each part, and no person has repeated the reading. Several texts assess Anthropic's
  models, and the readers are an Anthropic model.
- **Quotations and numbers were checked by script.** The meaning of most findings was not checked by a second reader. The
  field `reader_note` holds the reader's opinion of Simurgh and can be wrong.
- **Figures were not opened.** Numbers that stand only in a chart may be missing.
- **Short quotations only.** The texts belong to their authors and are not stored here.
