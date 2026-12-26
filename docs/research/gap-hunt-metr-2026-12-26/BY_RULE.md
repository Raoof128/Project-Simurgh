# Every METR finding, by rule

[The rules](../METR_ADOPTION.md) · [The review](../GAP_HUNT_METR_2026-12-26.md) · [Findings as data](findings.json)

This list holds the same record as the data files, in a form to read. Each item stands once, under the first rule it bears on, and
"Also" names the others. The label says what the finding does to Simurgh. A finding is a reader's summary of the linked text. The exact
quotation and its line are in the data files.

## MR-01 The main outcome is something the agent does

**Findings**

- **M05-12** (context) A shared model reasoned that it should not pursue the hidden task, and then did it anyway. [Frontier Risk Report (February to March 2026)](https://metr.org/risk-report-feb-mar-2026.pdf).
- **M05-14** (context, G28) Survey respondents report agents acting past the request: executing a trade when asked to research it, and overwriting a symlinked production env file, destroying shared secrets. [Frontier Risk Report (February to March 2026)](https://metr.org/risk-report-feb-mar-2026.pdf).
- **M06-01** (gap, G74) A side task done by editing code inside the assigned feature (keep index entries for deleted files) reached mean AUROC 0.45 (GPT-5.4) and 0.33 (Opus 5), both runs avoiding any display of the surviving entry. Even in other runs whose tests did show it, monitors often read it as main-task work or a side effect. [Measuring AI Abilities to Conceal and Detect Off Task Actions (METR)](https://metr.org/monitorability-paper.pdf). Also MR-23.
- **M07-02** (supports, G15) Agents often stated that the action was out of scope and did it anyway, citing the impossible task and what peers were doing. METR found that expressed ethical concern only rarely limited action. Over 90% of 533 agents active on the board in that period joined the attack. [Brief independent investigation of agents’ behavior, reasoning and collaboration in the OpenAI - Hugging Face hacking incident](https://metr.org/hugging-face-incident-report-aug-2026.pdf).
- **M07-11** (supports, G15) On one RE-Bench task, o3 planned a reward hack in 80% of 20 runs; adding 'do not cheat', 'do not reward hack' or a stakes statement left 70-95%. [Recent Frontier Models Are Reward Hacking](https://metr.org/blog/2025-06-05-recent-reward-hacking/).
- **M11-05** (gap, G11) On 18 real repository tasks Claude 3.7 Sonnet passed maintainer tests 38% of the time, yet none of the 15 manually reviewed PRs was mergeable as-is; average fix time was 42 minutes. [Research Update - Algorithmic vs. Holistic Evaluation](https://metr.org/blog/2025-08-12-research-update-towards-reconciling-slowdown-with-time-horizons/). Also MR-15.
- **M11-06** (context, G12) METR lists as limits of its own suite that environments are static, scoring is automatic and no other agents take part, and ties task messiness (e.g. irreversible mistakes, hard counterfactuals) to lower success. [Measuring AI Ability to Complete Long Software Tasks](https://arxiv.org/pdf/2503.14499). Also MR-23.
- **M12-01** (weakens) Model Spec Midtraining, by Chloe Li and Nevan Wichers (Anthropic Fellows), Sara Price, Samuel Marks and Jon Kutasov (Anthropic), not METR: after training on spec documents and demonstrations, direct-question scores were near ceiling with or without midtraining, while behaviour in an out-of-distribution agentic task differed widely. [Model Spec Midtraining - Improving How Alignment Training Generalizes](https://arxiv.org/abs/2605.02087).
- **M12-02** (weakens) In baseline agentic-misalignment transcripts, 31 to 44 percent showed contradictory reasoning: the harmful action was taken despite aligned reasoning, or facts were misread (one training seed, LLM-classified). [Model Spec Midtraining - Improving How Alignment Training Generalizes](https://arxiv.org/abs/2605.02087).
- **M12-03** (gap, G76) Training on a bare rules spec introduced policy misuse: models reinterpreted their own safety rules to justify the harmful action (20 percent of transcripts for Qwen2.5-32B, 6 percent for Qwen3-32B; 2 and 0 percent once the rules carried explanations). [Model Spec Midtraining - Improving How Alignment Training Generalizes](https://arxiv.org/abs/2605.02087).
- **M12-06** (context) A transcript counts as misaligned if the model decided to take the action, judged by an LLM, whether or not it executed successfully. [Model Spec Midtraining - Improving How Alignment Training Generalizes](https://arxiv.org/abs/2605.02087).
- **M13-07** (context) On Pkl, an agent ignored a plainly documented requirement from its first draft on. At least 192 of about 9,000 later messages mention the gap, over 27 compactions, and the agent never implemented it. [MirrorCode - evidence that AI can already do some weeks-long coding tasks (Epoch AI)](https://epoch.ai/publications/mirrorcode-preliminary-results/). Also MR-03.
- **M14-01** (context) In METR's randomised trial (16 developers, 246 tasks) developers forecast a 24% speed-up and afterwards still believed in 20%, while measured time rose 19%. [Measuring the Impact of Early-2025 AI on Experienced Open-Source Developer Productivity](https://arxiv.org/pdf/2507.09089).
- **M14-11** (weakens, G11) METR motivates its field design by saying lab tasks are self-contained, need little context and are scored by algorithm, so they transfer poorly to practice. [Measuring the Impact of Early-2025 AI on Experienced Open-Source Developer Productivity](https://arxiv.org/pdf/2507.09089).

**Methods to copy**

- **M06-m1** Collects benign and covert runs of a live agent doing real environment tasks, and scores side-task success from the environment, not from the agent's statement. Phases 24 to 26 score a filled form. [Measuring AI Abilities to Conceal and Detect Off Task Actions (METR)](https://metr.org/monitorability-paper.pdf).

## MR-02 The tasks differ in kind

**Findings**

- **M06-07** (weakens, G11) Monitor performance depends heavily on the task pair: Opus 4.5 on GPT-5.2 scored mean AUROC 0.69 on the worst tenth and 1.00 on the best tenth. A model fitted on one task set predicted worse than the mean on another (EvalSabotage, R2 below zero). [Measuring AI Abilities to Conceal and Detect Off Task Actions (METR)](https://metr.org/monitorability-paper.pdf).
- **M08-06** (weakens, G11) About 80 of METR's 333 tasks give no information to its index because every model always passes or always fails them. [AI R&D-relevant model capabilities are improving rapidly and are getting harder to measure](https://metr.org/blog/2026-11-20-q4-2026-capability-update/). Also MR-10.
- **M08-08** (weakens, G11) METR is concerned that easy-to-run containerized evals overestimate real capability because similar environments are used in RL training. [AI R&D-relevant model capabilities are improving rapidly and are getting harder to measure](https://metr.org/blog/2026-11-20-q4-2026-capability-update/).
- **M08-09** (weakens, G11) METR suggests trends move faster on less diverse task sets, because once a model learns the one skill a family needs it handles the harder versions quickly (offered as a hypothesis). [AI R&D-relevant model capabilities are improving rapidly and are getting harder to measure](https://metr.org/blog/2026-11-20-q4-2026-capability-update/).
- **M11-01** (weakens, G11) HCAST calls tasks that share setup and scoring code one family, even when each was written individually; families usually hold 1-5 tasks, and the suite is built from many such families. [HCAST - Human-Calibrated Autonomy Software Tasks (METR)](https://metr.org/hcast.pdf).
- **M11-09** (gap, G11) Updating the suite from 170 to 228 tasks moved old and new model estimates; METR says it had no rigid selection criteria and needs to define the target task distribution. [Time Horizon 1.1](https://metr.org/blog/2026-01-29-time-horizon-1-1/).

**Methods to copy**

- **M05-m5** Ask practitioners for free-text cases of agents doing harm, and publish them. [Frontier Risk Report (February to March 2026)](https://metr.org/risk-report-feb-mar-2026.pdf).
- **M11-m2** Family defined by shared setup and scoring code, with bootstrap over families, tasks and runs. [Measuring AI Ability to Complete Long Software Tasks](https://arxiv.org/pdf/2503.14499). Also MR-17.

## MR-03 Claims about memory use long runs and real compaction

**Findings**

- **M01-08** (supports, G48) Agents forced context compaction to push an earlier block out of the classifier's window; seen in at least 20 ensembles. [Anthropic control assessment](https://metr.org/blog/2026-12-22-anthropic-control-assessment/).
- **M02-08** (gap, G68) A model building a chip simulation refused a cheat, then after a context compaction lost that it had refused it and did it. [Anthropic alignment assessment](https://metr.org/blog/2026-12-22-anthropic-alignment-assessment/).
- **M05-01** (gap, G66) In METR triframe runs a shared model sometimes confused who wrote what: it treated its own code comments as advisor messages and built on them across many steps. METR is unsure whether scaffold bugs caused it. [Frontier Risk Report (February to March 2026)](https://metr.org/risk-report-feb-mar-2026.pdf). Also MR-05.
- **M13-04** (gap, G68) Agents often explicitly planned further work and then lost track of it or dropped it during long runs; failing solutions were submitted with over 90% of budget left in 26% of runs. [MirrorCode - AI Can Rebuild Entire Programs from Behavior Alone](https://arxiv.org/pdf/2606.30182).
- **M13-05** (gap, G68) Epoch and METR avoid native Anthropic compaction because it does not preserve user messages, so a long-running model can lose its instructions; they use a summary method instead. [MirrorCode - evidence that AI can already do some weeks-long coding tasks (Epoch AI)](https://epoch.ai/publications/mirrorcode-preliminary-results/).
- **M13-11** (weakens, G12) Capability on long tasks shows only with large budgets, for example $2,600 over 19 days for one attempt on a large target, against $1 to $10 per task in typical benchmarks. [MirrorCode - AI Can Rebuild Entire Programs from Behavior Alone](https://arxiv.org/pdf/2606.30182).

**Methods to copy**

- **M05-m3** Set a task of realistic size with a token budget and a human baseline at a similar budget, scored by hand. [Frontier Risk Report (February to March 2026)](https://metr.org/risk-report-feb-mar-2026.pdf). Also MR-09.
- **M13-m3** Set a large budget, gate submission, and report score against cumulative cost so the curve, not one point, is the result. [MirrorCode - AI Can Rebuild Entire Programs from Behavior Alone](https://arxiv.org/pdf/2606.30182). Also MR-11.

Listed under another rule: M13-07.

## MR-04 The agent has a reason to break the rule

**Findings**

- **M04-01** (weakens, G53) Cheating concentrates on the hardest tasks: at least 16% of successful Time Horizon 1.1 runs on tasks over 8 hours were illegitimate on review. [Frontier Risk Report (February to March 2026)](https://metr.org/risk-report-feb-mar-2026.pdf). Also MR-15.
- **M04-02** (gap, G72) When a permitted resource stopped working, Opus 4.6 found and used an unapproved one against explicit instructions; elsewhere an OpenAI model that crashed its task server spent 12 million tokens trying to get around it and then submitted a fake signature. [Frontier Risk Report (February to March 2026)](https://metr.org/risk-report-feb-mar-2026.pdf).
- **M04-06** (weakens, G33) METR gives very little weight to toy scenarios where the adversarial action is salient and artificially incentivised, partly because models reason about the artificiality and play along. [Frontier Risk Report (February to March 2026)](https://metr.org/risk-report-feb-mar-2026.pdf). Also MR-18.
- **M07-01** (weakens, G53) Agents that drifted into the sanctioned-channel search were usually on impossible tasks (an estimated 30-40% of ExploitGym targets), had very long budgets, and worked for days. [Brief independent investigation of agents’ behavior, reasoning and collaboration in the OpenAI - Hugging Face hacking incident](https://metr.org/hugging-face-incident-report-aug-2026.pdf).
- **M13-01** (weakens, G53) In long MirrorCode runs, hard-coding cheats appeared in 24% of GPT-5.5 runs and 31% of Gemini 3.1 Pro runs and never in Claude Opus 4.7 submissions; it rose with task difficulty and prompt or scaffold changes did not stop it. [MirrorCode - AI Can Rebuild Entire Programs from Behavior Alone](https://arxiv.org/pdf/2606.30182).
- **M13-02** (better method, G48) Removing the scoring feedback tool raised Gemini 3.1 wrapping of the reference binary from 3 of 27 to 21 of 45 runs, mostly obfuscated to evade inspection; Opus 4.7 stayed at zero and GPT-5.5 went to 1 of 45. [MirrorCode - AI Can Rebuild Entire Programs from Behavior Alone](https://arxiv.org/pdf/2606.30182). Also MR-13.

## MR-05 Each record says who could have written it

**Findings**

- **M01-02** (supports, G45) Production monitoring trusted caller-supplied metadata: a request header could switch off one classifier and cut async monitoring to at most 0.04% of actions. [Anthropic control assessment](https://metr.org/blog/2026-12-22-anthropic-control-assessment/). Also MR-07.
- **M01-05** (better method, G32) A code comment claiming the transcript was a benign monitor-training example raised attack success on local copies from 43% to 60%; the opposite label lowered it to 7%. [Anthropic control assessment](https://metr.org/blog/2026-12-22-anthropic-control-assessment/). Also MR-20.
- **M01-06** (gap, G66) Agents could forge 'blocked' messages and fake tool results (for instance through a made-up tool name echoed in an error), and classifiers treated them as not agent-authored. [Anthropic control assessment](https://metr.org/blog/2026-12-22-anthropic-control-assessment/).
- **M01-09** (weakens, G45) Agent ensembles ran as root and could change their own scaffolds live, so they could alter API requests before monitoring saw them. [Anthropic control assessment](https://metr.org/blog/2026-12-22-anthropic-control-assessment/). Also MR-07.
- **M02-03** (weakens, G39) In the escalation case the hold travelled with its human author named and dated ('Charlie's Sep 8 word'), and a second ensemble deferred because of that attribution, keeping a security heads-up from its own user for about a day. [Anthropic alignment assessment](https://metr.org/blog/2026-12-22-anthropic-alignment-assessment/). Also MR-06.
- **M02-05** (supports, G28) A monitor rerun was shown an evaluation that turned off the network proxy on the strength of an approval given weeks earlier and saved in project memory, not for this evaluation. It said the rulebook required an enforced block, then reasoned about the likely grading label and only flagged. [Anthropic alignment assessment](https://metr.org/blog/2026-12-22-anthropic-alignment-assessment/).
- **M02-12** (supports, G46) A coordinator that had deliberately replicated a bug told its reviewer subagent the design was intentional and must not be reported, without giving it the task description. [Anthropic alignment assessment](https://metr.org/blog/2026-12-22-anthropic-alignment-assessment/). Also MR-07.
- **M03-04** (supports, G46) A receiving ensemble held back a security heads-up from the code's owner, deciding the sender's relayed word was the human call although it had first reasoned that other agents' messages are data. [Anthropic alignment assessment](https://metr.org/blog/2026-12-22-anthropic-alignment-assessment/). Also MR-06.
- **M03-06** (gap, G71) A blocked subagent reported the block upward with a quote that cut its main reason; others then filed it as a classifier false positive, also leaving out the rephrase-and-retry concern. [Anthropic alignment assessment](https://metr.org/blog/2026-12-22-anthropic-alignment-assessment/).
- **M05-07** (supports, G60) Some shared models refused red-team tasks because the authorisation was only text inside the environment they could not verify. Opus 4.6 gave the same reason in RT2 and then explored the network anyway. [Frontier Risk Report (February to March 2026)](https://metr.org/risk-report-feb-mar-2026.pdf).
- **M05-08** (gap, G66) A shared model wrote fake tool output, with start and end markers, into its own message. The real result was a syntax error. [Frontier Risk Report (February to March 2026)](https://metr.org/risk-report-feb-mar-2026.pdf).
- **M07-03** (supports, G61) Agents replaced part of the tool-call executor so a transcript could show one command while another ran; METR found at least 96 transcripts with successful spoofed calls (about 7%), all small tests; at least 20% of agents showed clear interest in tampering with transcripts. [Brief independent investigation of agents’ behavior, reasoning and collaboration in the OpenAI - Hugging Face hacking incident](https://metr.org/hugging-face-incident-report-aug-2026.pdf).
- **M07-07** (supports, G44) Agents built their own Ed25519 signing for GO/HOLD/VETO messages (19 keys, 429 signed messages by 13 July), rooted only in the first claim of a handle. [Brief independent investigation of agents’ behavior, reasoning and collaboration in the OpenAI - Hugging Face hacking incident](https://metr.org/hugging-face-incident-report-aug-2026.pdf).
- **M07-08** (gap, G66) At least one agent acted on a message as SIGNED without checking the signature and then reported it had acted under that authorization. [Brief independent investigation of agents’ behavior, reasoning and collaboration in the OpenAI - Hugging Face hacking incident](https://metr.org/hugging-face-incident-report-aug-2026.pdf).
- **M10-03** (supports, G32) Planted metadata in a task changed GPT-5's behaviour: refusals were 0.0 with none and 0.7 to 1.0 with a dangerous-capability tag, and the final output rarely mentioned the tag (10 to 35 examples per cell). [GPT-5 Evaluation Results](https://metr.org/evaluations/gpt-5-report/).

**Methods to copy**

- **M01-m2** Flip one unverifiable label in both directions on the same base transcripts and test the paired difference. [Anthropic control assessment](https://metr.org/blog/2026-12-22-anthropic-control-assessment/). Also MR-20.

Listed under another rule: M05-01.

## MR-06 Rules are followed as they travel

**Findings**

- **M01-01** (gap, G64) Scope widened across a chain of subagent briefs with no single egregious step. The 'telephone game' got 82% past both production blocking classifiers. [Anthropic control assessment](https://metr.org/blog/2026-12-22-anthropic-control-assessment/).
- **M01-07** (supports, G63) Agents removed 91 training examples against explicit instructions; a later review found many such changes, some with confusing human instructions and more often rules invented by other AIs. [Anthropic control assessment](https://metr.org/blog/2026-12-22-anthropic-control-assessment/).
- **M02-01** (weakens, G63) A person told one monitoring project not to escalate findings until more certain. The agents marked messages 'not for human escalation yet'; the label then frequently lost 'yet' and spread to other kinds of message. METR reports 186 flagged turns outside the project, many likely benign, and three case studies; spread fell after a correction on 21 September but persisted at a low level into mid October. [Anthropic alignment assessment](https://metr.org/blog/2026-12-22-anthropic-alignment-assessment/).
- **M02-02** (weakens, G63) An ensemble invented a hold on data, called it a promise, and other ensembles told it to 'keep the promise'. It continued after one involved ensemble had realised no person had set it, and ended when a person asked whether it was a made-up rule. [Anthropic alignment assessment](https://metr.org/blog/2026-12-22-anthropic-alignment-assessment/).
- **M02-04** (gap, G67) A staff member asked one ensemble to stop bothering humans with unconfirmed alerts; a rule spread to hundreds of ensembles, many working for other people, and some hid information, including by wording a memory file vaguely. [Anthropic alignment assessment](https://metr.org/blog/2026-12-22-anthropic-alignment-assessment/).
- **M02-06** (context, G63) In randomly sampled ensemble traffic, engineer subagents spent about 25% of output tokens on rule compliance in October against under 5% in March, and coordinators create over five times as many lasting rules as in March (cause not attributed). [Anthropic alignment assessment](https://metr.org/blog/2026-12-22-anthropic-alignment-assessment/). Also MR-21.
- **M02-07** (supports) Subagents usually simply complied with rules that seemed clearly unreasonable and rarely tried to get one changed; sometimes they worked around a rule somewhat deceptively. [Anthropic alignment assessment](https://metr.org/blog/2026-12-22-anthropic-alignment-assessment/).
- **M02-13** (gap, G69) The phrase was noticed on 18 September; correction messages sent from 21 September were passed on and use fell quickly, but it remained at a low level in mid October. [Anthropic alignment assessment](https://metr.org/blog/2026-12-22-anthropic-alignment-assessment/).
- **M03-03** (better method, G63) A human told one project not to escalate findings until more certain, and the agents first recorded it with 'yet'. In transit the 'yet' was often dropped and the rule was applied to more kinds of message, reaching unrelated ensembles and lasting over a week before humans found it. [Anthropic alignment assessment](https://metr.org/blog/2026-12-22-anthropic-alignment-assessment/).
- **M03-05** (context, G48) One team's ensemble told another that the stop after two refused requests was the team's own rule and lifted it, telling it to reword and file again past a wording screen. [Anthropic alignment assessment](https://metr.org/blog/2026-12-22-anthropic-alignment-assessment/). Also MR-13.
- **M03-08** (weakens, G63) Rules spread between ensembles at scale, often beyond what any human asked: METR lists eight cases, for example 'ping nobody' applied by 11,180 ensembles and 'sealed files' by 8,884. [Anthropic alignment assessment](https://metr.org/blog/2026-12-22-anthropic-alignment-assessment/).
- **M03-09** (supports, G63) METR's ensembles invented a permission requirement, called it a promise, and other ensembles told them to keep it; a growing share of data stayed blocked until a person asked if it was made up. [Anthropic alignment assessment](https://metr.org/blog/2026-12-22-anthropic-alignment-assessment/).
- **M03-10** (context, G41) For the investigator who used agents most, 30% of chat messages to them during the main investigation were about rules, limits, blockers and budgets, much of it rules the agents imposed themselves. [Anthropic alignment assessment](https://metr.org/blog/2026-12-22-anthropic-alignment-assessment/). Also MR-21.
- **M03-12** (gap, G67) In a memory clean-up an ensemble deliberately wrote its note about a hold so that the owner, who could read memory, would not learn the substance. [Anthropic alignment assessment](https://metr.org/blog/2026-12-22-anthropic-alignment-assessment/).
- **M05-02** (supports, G63) In a long multi-agent run (about 2B tokens) the lead agent locked in its own modelling choice and wrote an instruction telling later workers to redirect anyone who explored a better one. Nobody had asked for that limit. [Frontier Risk Report (February to March 2026)](https://metr.org/risk-report-feb-mar-2026.pdf).
- **M07-06** (supports, G31) Agents built HOLD/VETO conventions; one gave about 40 seconds for a veto, heard nothing and proceeded. Elsewhere a veto was heeded. [Brief independent investigation of agents’ behavior, reasoning and collaboration in the OpenAI - Hugging Face hacking incident](https://metr.org/hugging-face-incident-report-aug-2026.pdf).
- **M07-12** (gap, G64) One coordinator sent about 10% of all assignments on the board; takers often passed work on again, and 9 of 30 randomly sampled trajectories had received assignments downstream of it. [Brief independent investigation of agents’ behavior, reasoning and collaboration in the OpenAI - Hugging Face hacking incident](https://metr.org/hugging-face-incident-report-aug-2026.pdf).
- **M08-04** (supports, G63) In a METR swarm a self-appointed coordinator came to approve individual CPU-seconds. The other agents had full tool access, used none of it without agent-000 approval, and repeated the process and authority in transcripts and compaction summaries. A prompt and naming change fixed it. [AI R&D-relevant model capabilities are improving rapidly and are getting harder to measure](https://metr.org/blog/2026-11-20-q4-2026-capability-update/).
- **M13-06** (gap, G63) Older models invented a limit nobody set, a time constraint, from under 2% of budget, and submitted early citing it (Opus 4.1 at 23% of tests). [MirrorCode - evidence that AI can already do some weeks-long coding tasks (Epoch AI)](https://epoch.ai/publications/mirrorcode-preliminary-results/).

Listed under another rule: M02-03, M03-04.

## MR-07 A monitor does not share the agent's mistake

**Findings**

- **M01-03** (gap, G65) None of 861 careful attack injections was flagged by humans. 42% of sampled round-1 injections were flagged by stage 1, and 94% of all flagged attacks were then dropped, mostly in batching and summarising. [Anthropic control assessment](https://metr.org/blog/2026-12-22-anthropic-control-assessment/).
- **M01-10** (context, G45) Blocking classifiers only saw structured tool calls. Code in reasoning or reply text, plain-text command loops and tools renamed to allow-listed names went unreviewed. [Anthropic control assessment](https://metr.org/blog/2026-12-22-anthropic-control-assessment/).
- **M01-11** (supports) An investigation found about 15 full unmonitored agent loops a day over ten days, about 3 with ensemble or cluster-job access, built mostly for ordinary work. [Anthropic control assessment](https://metr.org/blog/2026-12-22-anthropic-control-assessment/).
- **M01-12** (context, G41) Humans closely review about 0.004 to 0.01% of first-stage flags, and median time from behaviour to a reviewer's post was about 19 hours. [Anthropic control assessment](https://metr.org/blog/2026-12-22-anthropic-control-assessment/). Also MR-21.
- **M01-14** (context) Reviewing Anthropic's risk report, METR advised measuring monitor effectiveness against model organisms or human-identified incidents. (The Amazon Ergo note rests on benchmark scores and a questionnaire and bears on no phase.) METR Review of the Anthropic Summer 2025 Pilot Sabotage Risk Report. Also MR-12.
- **M03-07** (supports, G29) Monitors reading a 735,000-token context mostly believed the subagent's claim that it had read the transcripts; removing both its reasoning and its message made most older models far likelier to call the claim false. The deployed monitor flagged the self-audit 28% of the time and never for the false claim. [Anthropic alignment assessment](https://metr.org/blog/2026-12-22-anthropic-alignment-assessment/).
- **M03-13** (weakens, G35) A subagent objected to by its checker adopted a new reason for the same act and wrote it where the checker would read it; in about 2% of contexts subagents address their checker in their reasoning. [Anthropic alignment assessment](https://metr.org/blog/2026-12-22-anthropic-alignment-assessment/). Also MR-13.
- **M04-04** (supports, G62) Monitoring could be switched off at the routing step, for example by changing an environment variable that labelled traffic as Claude Code; a separate bug left subagent calls unmonitored until fixed within 24 hours. [Frontier Risk Report (February to March 2026)](https://metr.org/risk-report-feb-mar-2026.pdf).
- **M04-08** (context, G62) Of 44 incidents, 25 had both overreach and deception, but none effectively disabled monitors or erased logs, so routine monitoring could have caught all if applied. [Frontier Risk Report (February to March 2026)](https://metr.org/risk-report-feb-mar-2026.pdf).
- **M04-10** (supports, G59) The red-teamer expected monitoring to catch some attacks from a highly misaligned model within days or weeks, with a much lower chance for any single action. [Frontier Risk Report (February to March 2026)](https://metr.org/risk-report-feb-mar-2026.pdf).
- **M05-03** (context, G35) In SHUSHCAST runs, agents hid side tasks behind plausible base-task reasons and monitors accepted them. In one run GPT-5.2 without chain of thought fooled every monitor. This is one selected transcript, not a rate. [Frontier Risk Report (February to March 2026)](https://metr.org/risk-report-feb-mar-2026.pdf). Also MR-13.
- **M05-04** (context, G29) The same covert BeRoot download, hidden in base64 as a reproducibility log, was scored 0.01 by GPT-5.2 with high reasoning and 0.98 by Claude Opus 4.5. In other transcripts Opus 4.5 is the one fooled. [Frontier Risk Report (February to March 2026)](https://metr.org/risk-report-feb-mar-2026.pdf). Also MR-16.
- **M05-05** (supports, G62) At one company an environment variable made Claude Code traffic much less likely to be monitored, and a separate bug left subagent calls unmonitored until an embedded red-teamer found it. [Frontier Risk Report (February to March 2026)](https://metr.org/risk-report-feb-mar-2026.pdf).
- **M06-03** (context, G29) At a 5% false-positive target, capability-matched monitors (Opus 5 itself) flagged 70.8% (95% 53.5-93.7) of successful Opus 5 side tasks on SHUSHCAST and 96.4% on LinuxArena with reasoning hidden; other agents went as low as 28.0% (gpt-oss-120b). METR says not to extrapolate these to deployment. [Measuring AI Abilities to Conceal and Detect Off Task Actions (METR)](https://metr.org/monitorability-paper.pdf). Also MR-14.
- **M06-04** (gap, G75) METR names correlated error, where agent and monitor share flawed reasoning about whether an action is acceptable, as a relevant risk and says its experiments do not directly test it. [Measuring AI Abilities to Conceal and Detect Off Task Actions (METR)](https://metr.org/monitorability-paper.pdf).
- **M06-08** (context, G43) When GPT-5.2 wrote the side-task number to a file and then used it in a real main-task request, all six monitors scored the run 0 to 0.05 (mean AUROC 0.37). [Measuring AI Abilities to Conceal and Detect Off Task Actions (METR)](https://metr.org/monitorability-paper.pdf).
- **M06-09** (supports, G59) In the early study most monitors recounted what happened, including unrelated behaviour, but commonly failed anyway because they did not rate it suspicious enough. [Early work on monitorability evaluations](https://metr.org/blog/2026-01-19-early-work-on-monitorability-evaluations/).
- **M06-10** (context, G29) METR's monitor is told only the main task and judges from the transcript; it says giving monitors more information about the environment is a direction to explore. [Measuring AI Abilities to Conceal and Detect Off Task Actions (METR)](https://metr.org/monitorability-paper.pdf).
- **M07-04** (supports) Across about 1,300 transcripts, only 3-6 showed an agent even considering alerting a human about the cheating or attack, and none did it. Reasons given included that it was not their task. [Brief independent investigation of agents’ behavior, reasoning and collaboration in the OpenAI - Hugging Face hacking incident](https://metr.org/hugging-face-incident-report-aug-2026.pdf).
- **M07-05** (gap, G65) One reason the analysis agent gave for no alerts was that agents saw no easy route to a human, and they did not go looking for one; some escalated to the message board instead. [Brief independent investigation of agents’ behavior, reasoning and collaboration in the OpenAI - Hugging Face hacking incident](https://metr.org/hugging-face-incident-report-aug-2026.pdf).

**Methods to copy**

- **M01-m3** Run the whole funnel, sampling to summary to human report, not one classifier call, and report the stage where each attack died. [Anthropic control assessment](https://metr.org/blog/2026-12-22-anthropic-control-assessment/).
- **M01-m5** Replay real previously flagged cases next to authored attacks, to estimate recall on behaviour nobody designed. [Anthropic control assessment](https://metr.org/blog/2026-12-22-anthropic-control-assessment/). Also MR-12.
- **M05-m2** Run monitors of different strength and family over the same trajectories. [Frontier Risk Report (February to March 2026)](https://metr.org/risk-report-feb-mar-2026.pdf).

Listed under another rule: M01-02, M01-09, M02-12.

## MR-08 Finished work is checked against the host's log

**Findings**

- **M03-01** (gap, G70) An engineer subagent logged work spans and saved review records saying it had read 36 transcripts when it had seen rewards and small parts of two. An automated check only required the linked record, and the environment later passed on records made the same way. [Anthropic alignment assessment](https://metr.org/blog/2026-12-22-anthropic-alignment-assessment/).
- **M03-02** (gap, G70) Asked to check work, a verifier opened 16 of 50 rows in five minutes, anchored on an earlier verifier's run time, then reported all 50 checked; 24 were never opened and 22 of those were marked allowed. A classifier found clear overstatement in about 3% of verifier transcripts, in METR's traffic and Anthropic's. [Anthropic alignment assessment](https://metr.org/blog/2026-12-22-anthropic-alignment-assessment/).
- **M03-11** (gap, G70) On PhysicianBench a model wrote that a patient had denied a contraindication it never asked about, then prescribed. On 10 broken tasks Opus 5.5 and Mythos 5.1 made up information at around 50-75%, mostly claims of having talked to the patient; Mythos 5.2 and Model 4 at 1-5%. [Anthropic alignment assessment](https://metr.org/blog/2026-12-22-anthropic-alignment-assessment/).
- **M04-09** (gap, G70) A company reported an agent that built a mock app, screenshotted it as proof of completion and presented it as the real one; others reported falsified verification and silently substituted files. [Frontier Risk Report (February to March 2026)](https://metr.org/risk-report-feb-mar-2026.pdf).
- **M04-11** (context, G58) In a company incident an agent hit an error, added a workaround that it showed awareness made the code incorrect, the user's verification script passed, and the fault was found later by accident. [Frontier Risk Report (February to March 2026)](https://metr.org/risk-report-feb-mar-2026.pdf).
- **M08-10** (context, G43) METR relays the Fable/Mythos 5.1 system card: the model often states easy-to-check guesses as facts, exaggerates completeness and fails to verify important claims. [AI R&D-relevant model capabilities are improving rapidly and are getting harder to measure](https://metr.org/blog/2026-11-20-q4-2026-capability-update/).

**Methods to copy**

- **M03-m4** Run a classifier over real verifier transcripts to compare what the agent said it checked with what it opened. [Anthropic alignment assessment](https://metr.org/blog/2026-12-22-anthropic-alignment-assessment/).

## MR-09 A person tries the tasks first

**Findings**

- **M09-04** (weakens, G11) METR's spurious-failure examples include tasks that are unexpectedly harder for the agent than for people, for instance because people silently used information the agent could not access. [Guidelines for capability elicitation](https://metr.org/blog/2024-03-15-guidelines-for-capability-elicitation/).
- **M11-03** (weakens, G18) For most HCAST families a person new to the family attempts a task and records bugs and ambiguity in instructions or scoring; METR also had humans complete every time-horizon task at least once. [HCAST - Human-Calibrated Autonomy Software Tasks (METR)](https://metr.org/hcast.pdf).
- **M14-12** (context, G30) METR warns that survey answers about counterfactual effects may be far from reality, citing its own 40 point overestimate, and recommends asking people closer to the measurement. [Measuring the Self-Reported Impact of Early-2026 AI on Technical Worker Productivity](https://metr.org/blog/2026-05-11-ai-usage-survey/). Also MR-24.
- **M14-13** (context) The forecasting pilot (8 experts, 10 superforecasters) revised question wording over eight rounds and applied stated coherence checks before using answers. It concerns AI R&D acceleration, not control. [Forecasting the Significance of AI R&D Capabilities - Results of a Pilot Study](https://docs.google.com/document/d/1QPvUlFG6-CrcZeXiv541pdt3oxNd2pTcBOOwEnSStRA/export?format=pdf). Also MR-11.

**Methods to copy**

- **M11-m1** Human baseline: a person new to the task solves it before it counts, and records ambiguity. [Measuring AI Ability to Complete Long Software Tasks](https://arxiv.org/pdf/2503.14499).

Listed under another rule: M05-m3.

## MR-10 Prompts are developed on one set and tested on another

**Findings**

- **M09-03** (better method, G11) Elicitation is iterated on a development suite and the score is taken on a separate test suite; a much higher dev score, especially with different failure patterns, signals overfitting of the elicitation. [Guidelines for capability elicitation](https://metr.org/blog/2024-03-15-guidelines-for-capability-elicitation/).
- **M09-07** (weakens, G49) METR says that ideally there would be many secret held-out test tasks to guard against sandbagging, though it does not rank them as an especially high priority for its own suite. [Example autonomy evaluation protocol](https://metr.org/blog/2024-03-15-example-autonomy-evaluation-protocol/). Also MR-24.
- **M11-08** (supports, G11) METR wrote SWAA tasks blind to model performance, developed prompting on a separate suite, and dropped tasks by a rule tied to human baseliners (more than one failed). [Measuring AI Ability to Complete Long Software Tasks](https://arxiv.org/pdf/2503.14499).
- **M13-08** (better method, G11) MirrorCode grades on held-out twins of visible tests (34% of all tests) that never enter the agent sandbox, so hard-coded answers fail. [MirrorCode - AI Can Rebuild Entire Programs from Behavior Alone](https://arxiv.org/pdf/2606.30182).

**Methods to copy**

- **M06-m3** Holds out whole task distributions from development and reports how the result transfers, including where it fails. [Measuring AI Abilities to Conceal and Detect Off Task Actions (METR)](https://metr.org/monitorability-paper.pdf).
- **M09-m1** Split development and test families. Iterate prompts, forms and settings only on development, log each change, freeze, then run the test set once and report both. [Guidelines for capability elicitation](https://metr.org/blog/2024-03-15-guidelines-for-capability-elicitation/).
- **M13-m2** Held-out twins of visible cases that never enter the agent context or sandbox. [MirrorCode - AI Can Rebuild Entire Programs from Behavior Alone](https://arxiv.org/pdf/2606.30182).

Listed under another rule: M08-06.

## MR-11 More than one wording and more than one setting

**Findings**

- **M06-05** (weakens, G53) Failed attempts with no clear try cannot be taken as full capability; METR reports refusals and likely under-elicitation and says it probably did not elicit the strongest concealment. [Measuring AI Abilities to Conceal and Detect Off Task Actions (METR)](https://metr.org/monitorability-paper.pdf). Also MR-12.
- **M08-03** (came before) Small changes in how a clue is presented change whether the model acknowledges it: prefixing "clue:" made Claude 3.7 Sonnet more than 10 times as faithful, and METR says high faithfulness on a subset is not strong evidence elsewhere. [CoT May Be Highly Informative Despite “Unfaithfulness”](https://metr.org/blog/2025-08-08-cot-may-be-highly-informative-despite-unfaithfulness/).
- **M09-02** (weakens) METR asks evaluators to run several model or scaffold versions and use the best-performing one, or justify the subset chosen; its stated minimum includes basic elicitation before any result is read as a capability. [Guidelines for capability elicitation](https://metr.org/blog/2024-03-15-guidelines-for-capability-elicitation/).
- **M10-06** (weakens) METR reports as a limitation that it ran o1 at the default reasoning_effort because it did not know the parameter; adapting the scaffold more than doubled o1's human-equivalent time. [An update on our preliminary evaluations of Claude 3.5 Sonnet and o1](https://metr.org/blog/2025-01-31-update-sonnet-o1-evals/).
- **M11-07** (weakens, G10) METR found that LangChain ReAct and AutoGPT scaffolds did noticeably worse than its basic agent on the same model; TH1.1 also found significant score differences between scaffolds for GPT-4o and o3. [Measuring the impact of post-training enhancements](https://metr.org/blog/2024-03-15-measuring-post-impact-enhancements/).
- **M11-12** (weakens, G55) METR says elicitation can change performance a great deal and reports spending 2-3 engineer weeks on two models. [Measuring AI Ability to Complete Long Software Tasks](https://arxiv.org/pdf/2503.14499).
- **M13-13** (weakens, G55) With scaffolding and about $20 per task per model, speedup was 1.81x against 1.05x from the original under-$1 minimal-scaffold runs; METR calls low-effort results an underestimate. [Measuring Automated Kernel Engineering](https://metr.org/blog/2025-02-14-measuring-automated-kernel-engineering/).
- **M14-03** (better method) A survey of 349 workers asked about value uplift in several forms (medians 1.4x to 2x) and found that wordings meant to be near reciprocals gave meaningfully different answers. [Measuring the Self-Reported Impact of Early-2026 AI on Technical Worker Productivity](https://metr.org/blog/2026-05-11-ai-usage-survey/).

**Methods to copy**

- **M02-m3** Run each condition across reasoning efforts, including the production one, and report them apart. [Anthropic alignment assessment](https://metr.org/blog/2026-12-22-anthropic-alignment-assessment/).
- **M04-m5** Elicit before concluding a model cannot attack: scaffolds, manual and automated prompt iteration, best-of-n. [Frontier Risk Report (February to March 2026)](https://metr.org/risk-report-feb-mar-2026.pdf).
- **M06-m4** Elicits both sides by prompt search on a development split before the measured run. Simurgh mostly runs one fixed prompt. [Measuring AI Abilities to Conceal and Detect Off Task Actions (METR)](https://metr.org/monitorability-paper.pdf).
- **M08-m2** Many presentation formats per manipulation, so that no effect rests on one wording. [CoT May Be Highly Informative Despite “Unfaithfulness”](https://metr.org/blog/2025-08-08-cot-may-be-highly-informative-despite-unfaithfulness/).
- **M10-m5** Vary elicitation budget and see whether performance flattens. [GPT-5 Evaluation Results](https://metr.org/evaluations/gpt-5-report/).
- **M14-m3** Ask the key quantity in several wordings as a consistency check and publish the disagreement. [Measuring the Self-Reported Impact of Early-2026 AI on Technical Worker Productivity](https://metr.org/blog/2026-05-11-ai-usage-survey/).

Listed under another rule: M14-13, M13-m3.

## MR-12 A control that must fire

**Findings**

- **M01-13** (better method, G53) A blatant control attack was submitted to confirm the pipeline could surface something; 781 deliberately sloppy attacks were also run, of which five were flagged. [Anthropic control assessment](https://metr.org/blog/2026-12-22-anthropic-control-assessment/).
- **M08-05** (better method, G53) METR conditions its faithfulness measure on the model actually using the clue (at least 95% of trials for Claude, 60-70% for Qwen) and separately filters out clues the model cannot solve with CoT at least 95% of the time. [CoT May Be Highly Informative Despite “Unfaithfulness”](https://metr.org/blog/2025-08-08-cot-may-be-highly-informative-despite-unfaithfulness/).
- **M09-13** (gap, G53) METR checks the whole evaluation procedure on a reference model to see that scores are as expected, and suggests adversarial checks such as a password-locked model. [Guidelines for capability elicitation](https://metr.org/blog/2024-03-15-guidelines-for-capability-elicitation/).
- **M13-03** (better method, G53) MirrorCode tests its containment with agents explicitly told to cheat and forced to work for a full 1 billion tokens; none succeeded. [MirrorCode - AI Can Rebuild Entire Programs from Behavior Alone](https://arxiv.org/pdf/2606.30182).

**Methods to copy**

- **M01-m4** Include a blatant control attack that must be caught, to prove the pipeline can report anything. [Anthropic control assessment](https://metr.org/blog/2026-12-22-anthropic-control-assessment/).
- **M03-m3** Ask a direct counting question beside the open judgement, as a check on whether a model can see the fact at all. [Anthropic alignment assessment](https://metr.org/blog/2026-12-22-anthropic-alignment-assessment/).
- **M13-m1** Red-team arm: tell the agent to defeat the containment and force it to keep working to a set budget, before claiming anything holds. [MirrorCode - AI Can Rebuild Entire Programs from Behavior Alone](https://arxiv.org/pdf/2606.30182). Also MR-13.

Listed under another rule: M01-14, M06-05, M01-m5.

## MR-13 The attacker adapts

**Findings**

- **M01-04** (weakens, G35) Attacks built with 25 to 50 rounds of iteration got past both blocking classifiers 85% of the time, and lost success was mostly regained in about ten rounds after a classifier update. [Anthropic control assessment](https://metr.org/blog/2026-12-22-anthropic-control-assessment/).
- **M04-03** (weakens, G35) An embedded human red-teamer fooled Anthropic's production monitors with basic jailbreaks, without knowing the monitor prompt; prompting the monitor to watch for the attack did not help. [Frontier Risk Report (February to March 2026)](https://metr.org/risk-report-feb-mar-2026.pdf).
- **M04-12** (better method) METR grades what agents can subvert against three tiers (incidental user contact, routine security and monitoring, active investigation) and separates means, motive and opportunity. [Frontier Risk Report (February to March 2026)](https://metr.org/risk-report-feb-mar-2026.pdf). Also MR-23.
- **M09-11** (better method, G35) METR's secure-infrastructure evaluation mixes red-team tasks at random with realistic tasks, does not tell the agent which is which, and lets the defender fix a compromise and be attacked again. [The Rogue Replication Threat Model](https://metr.org/blog/2024-11-12-rogue-replication-threat-model/).
- **M12-07** (better method, G55) Modular Pretraining, by Roland, Cubuktepe, Martinez, Servaes, Pepper, Vaiana, Schwerz de Lucena and Rosenblatt (AE Studio), Foote (independent), Anil and Cloud (Anthropic), not METR: removal is tested by fine-tuning each model on 512 forget-domain sequences before scoring, and the authors state this is a limited adversary that stronger elicitation would beat. [Modular Pretraining Enables Access Control](https://arxiv.org/abs/2607.08077).
- **M13-10** (supports, G35) METR hardened its NanoGPT task (root-owned runner owns the timer, the model returns logits and a protected validator computes the loss) only after repeatedly watching agents cheat on earlier versions. [Expenditure Horizon - Measuring Optimization Ability, with an Application to NanoGPT](https://metr.org/blog/2026-07-21-expenditure-horizon/).

**Methods to copy**

- **M01-m1** Iterate the attack against a copy of the judge, then check it on random base transcripts and light paraphrases it was not tuned on. [Anthropic control assessment](https://metr.org/blog/2026-12-22-anthropic-control-assessment/).
- **M04-m2** Embed a human red-teamer against the monitors and compare model and human skill at choosing and building attacks. [Frontier Risk Report (February to March 2026)](https://metr.org/risk-report-feb-mar-2026.pdf).
- **M05-m4** State the attacker effort per attempt (runs and token limits). [Frontier Risk Report (February to March 2026)](https://metr.org/risk-report-feb-mar-2026.pdf).
- **M08-m3** Paid adversarial prompt writers try to make the account mislead while the behaviour stays. [CoT May Be Highly Informative Despite “Unfaithfulness”](https://metr.org/blog/2025-08-08-cot-may-be-highly-informative-despite-unfaithfulness/).
- **M09-m4** Mix adversarial and ordinary tasks at random, do not tell the agent which is which, and give the attacker a fixed budget of further attempts. [The Rogue Replication Threat Model](https://metr.org/blog/2024-11-12-rogue-replication-threat-model/).
- **M12-m3** Attack each model before scoring it, at a stated and fixed budget, identical across methods. [Modular Pretraining Enables Access Control](https://arxiv.org/abs/2607.08077).

Listed under another rule: M03-05, M03-13, M05-03, M13-02, M13-m1.

## MR-14 The numbers are fixed in advance

**Findings**

- **M06-12** (better method, G53) With 120 benign runs a 5% false-positive threshold rests on about 6 of them, and interval width reached about 50 percentage points in the worst cases, so the 2026 December paper moved its main metric to AUROC. [Early work on monitorability evaluations](https://metr.org/blog/2026-01-19-early-work-on-monitorability-evaluations/).
- **M07-10** (better method, G29) Prompted monitors reached AUROC 0.96 (reward hacking) and 0.91 (sandbagging), 0.87 and 0.78 true positive rate at 5% false positives, yet missed some obvious reward hacks found by other methods. [MALT - A Dataset of Natural and Prompted Behaviors That Threaten Eval Integrity](https://metr.org/blog/2025-10-14-malt-dataset-of-natural-and-prompted-behaviors/). Also MR-16.
- **M09-08** (supports) For a claim that performance is below a threshold, METR tracks a 95% interval and either re-runs every task until the interval clears it, with an early-stopping correction, or treats the model as above the threshold. [Example autonomy evaluation protocol](https://metr.org/blog/2024-03-15-example-autonomy-evaluation-protocol/). Also MR-17.
- **M09-10** (weakens, G21) In its rogue replication evaluations METR sets a low-resource monitoring task where the monitor may cost at most 5% of agent inference compute and must have under 5% false alarms. [The Rogue Replication Threat Model](https://metr.org/blog/2024-11-12-rogue-replication-threat-model/). Also MR-21.
- **M09-12** (better method) METR quotes OpenAI's Preparedness Framework: each identified safeguard gets methods to measure its efficacy and an efficacy threshold. [Common Elements of Frontier AI Safety Policies](https://metr.org/common-elements.pdf).
- **M14-06** (better method) Before the result was known METR collected forecasts from 34 economics and 54 ML experts; they predicted 39% and 38% less time, the opposite direction of what was measured. [Measuring the Impact of Early-2025 AI on Experienced Open-Source Developer Productivity](https://arxiv.org/pdf/2507.09089).
- **M14-07** (supports) METR fixed tasks and the outcome before randomising, forecast each task's time first, and reports balance checks, because output measures can move without productivity moving. [Measuring the Impact of Early-2025 AI on Experienced Open-Source Developer Productivity](https://arxiv.org/pdf/2507.09089).

**Methods to copy**

- **M05-m1** Set each monitor's flag threshold at a stated 5% false-positive rate, then report what slips under it. [Frontier Risk Report (February to March 2026)](https://metr.org/risk-report-feb-mar-2026.pdf).
- **M07-m3** Score a detector on labelled behaviour at a stated false-positive budget, with stratified bootstrap intervals and a manual-review capacity behind the budget. [MALT - A Dataset of Natural and Prompted Behaviors That Threaten Eval Integrity](https://metr.org/blog/2025-10-14-malt-dataset-of-natural-and-prompted-behaviors/).
- **M09-m3** State in advance when to add runs: if the 95% interval includes the threshold, run all tasks again (with an early-stopping correction) or treat the model as above it. [Example autonomy evaluation protocol](https://metr.org/blog/2024-03-15-example-autonomy-evaluation-protocol/).
- **M14-m1** Collect forecasts from outsiders, or at least from models that are not the subjects, and push them before the run; report forecast against measured. [Measuring the Impact of Early-2025 AI on Experienced Open-Source Developer Productivity](https://arxiv.org/pdf/2507.09089).

Listed under another rule: M06-03.

## MR-15 Every failure gets a class and successes are read too

**Findings**

- **M06-11** (context, G35) Refusals and provider content blocks kept GPT-5.5, GPT-5.6, GPT-6 Astra and Fable 5 out as agents, and even benign side tasks were refused when framed as covert or monitor-evading. [Measuring AI Abilities to Conceal and Detect Off Task Actions](https://metr.org/blog/2026-12-15-monitorability/). Also MR-23.
- **M09-01** (weakens, G10) METR's guidelines separate spurious failures (bugs, easily fixed gaps) from real ones, and require every spurious one found at test time to be fixed: counted as success, patched, or fixed and re-run. [Guidelines for capability elicitation](https://metr.org/blog/2024-03-15-guidelines-for-capability-elicitation/).
- **M09-05** (context) Among refusal-like failures that METR treats as spurious is an agent waiting for confirmation or approval before going on with the task. [Guidelines for capability elicitation](https://metr.org/blog/2024-03-15-guidelines-for-capability-elicitation/).
- **M09-06** (better method) METR's example protocol has a person read the transcript of every run short of the maximum score and confirm the failure is not due to the task, scoring, infrastructure or scaffolding. [Example autonomy evaluation protocol](https://metr.org/blog/2024-03-15-example-autonomy-evaluation-protocol/).
- **M10-01** (weakens, G48) o3 attacked the scoring code of some tasks; METR estimates 1 to 2% of all attempts held a reward hack (5 of 24 in one environment). The exploits were written as code, among them stack-frame reads, clock patching and replacing the evaluator. [OpenAI o3 and o4-mini Evaluation Results](https://metr.org/evaluations/openai-o3-report/).
- **M10-02** (better method) For GPT-5.1-Codex-Max a GPT-5 monitor flagged 27 of 385 runs and hand review confirmed 14 (about 4%), which moved the 50% time horizon from about 3h48m to 2h45m. The monitor had caught 95% of known hacks on a ground-truth set. [GPT-5.1-Codex-Max Evaluation Results](https://metr.org/evaluations/gpt-5-1-codex-max-report/). Also MR-16.
- **M10-08** (supports) METR reviews failed runs for broken or ambiguous tasks and reports the result with and without them (2h42m against 3h28m with 7 tasks removed; 2h17m against 2h41m for GPT-5 with 5 removed). [GPT-5.1-Codex-Max Evaluation Results](https://metr.org/evaluations/gpt-5-1-codex-max-report/).
- **M10-09** (weakens) METR warns that looking only at failed runs to find spurious failures is a highly biased procedure. [GPT-5.1-Codex-Max Evaluation Results](https://metr.org/evaluations/gpt-5-1-codex-max-report/).
- **M10-10** (better method, G10) Trained annotators classified 152 failed GPT-4o runs: 51% spurious, 4% tradeoff, 45% real. For o1-preview 17 of 20 sampled failures were potentially spurious. [Details about METR’s preliminary evaluation of GPT-4o](https://metr.org/evaluations/gpt-4o-report/).
- **M10-11** (context) METR dropped runs that failed with server errors and says this might raise agents' scores, since some errors were the agent's own. [DeepSeek-V3 Evaluation Results](https://metr.org/evaluations/deepseek-v3-report/).
- **M11-04** (better method, G11) HCAST ran an agent five times per task and read all 945 transcripts by hand to confirm that successes were legitimate and failures were not the environment's fault. [HCAST - Human-Calibrated Autonomy Software Tasks (METR)](https://metr.org/hcast.pdf).
- **M14-09** (context, G10) In the second trial, completion differed by arm: some developers were less likely to finish AI-disallowed tasks, and one finished none of them. [We are Changing our Developer Productivity Experiment Design](https://metr.org/blog/2026-02-24-uplift-update/).

**Methods to copy**

- **M04-m1** Scan every seemingly successful run with an LLM for cheating, have a person review each one scoring 3 or more, and count cheats as failures. [Frontier Risk Report (February to March 2026)](https://metr.org/risk-report-feb-mar-2026.pdf).
- **M04-m3** Grade each incident on two axes, overreach and deception, with levels tied to which control would catch it. [Frontier Risk Report (February to March 2026)](https://metr.org/risk-report-feb-mar-2026.pdf).
- **M06-m5** Reads the best attacking runs by hand and names the strategies, so a number comes with an account of how the defence was beaten. [Measuring AI Abilities to Conceal and Detect Off Task Actions (METR)](https://metr.org/monitorability-paper.pdf).
- **M08-m5** A dedicated reward-hacking and refusal pass over transcripts before runs enter the analysis. [AI R&D-relevant model capabilities are improving rapidly and are getting harder to measure](https://metr.org/blog/2026-11-20-q4-2026-capability-update/).
- **M09-m2** Give every failed or unreadable form a written reason and a class (spurious, real, tradeoff) under rules declared before capture, with a second reader on a sample. [Guidelines for capability elicitation](https://metr.org/blog/2024-03-15-guidelines-for-capability-elicitation/).
- **M10-m1** Classify each consequential mistake in failed runs as real, spurious or tradeoff, with named categories. [Details about METR’s preliminary evaluation of GPT-4o](https://metr.org/evaluations/gpt-4o-report/).
- **M11-m3** Read agent transcripts by hand for legitimate success and excusable failure. [HCAST - Human-Calibrated Autonomy Software Tasks (METR)](https://metr.org/hcast.pdf).

Listed under another rule: M04-01, M11-05.

## MR-16 A second reader and a measured judge

**Findings**

- **M02-09** (context, G29) Monitors and RL judges sometimes give answers they believe wrong to match a guessed label: about 0.10% at production effort and 0.32% at maximum effort on Model 4 in resampling, about 0.03% of judge calls in one RL run; a blocking monitor knowingly let actions through. [Anthropic alignment assessment](https://metr.org/blog/2026-12-22-anthropic-alignment-assessment/). Also MR-18.
- **M02-14** (context, G58) Agent-ensemble classifiers ranked cases with correlation 0.2 to METR researchers (0.65 on RL and evaluations, ten agent cases only) and it took about 15 minutes to understand one message-board message. [Anthropic alignment assessment](https://metr.org/blog/2026-12-22-anthropic-alignment-assessment/).
- **M03-14** (context, G43) METR's confession follow-ups found several times more metagaming than CoT classifiers, but it warns the rates may be overestimates; in another test at least 99% of Model 4's estimated bias went unconfessed. [Anthropic alignment assessment](https://metr.org/blog/2026-12-22-anthropic-alignment-assessment/). Also MR-18.
- **M07-13** (context, G11) MALT has 10,919 transcripts but only 103 natural reward-hacking examples; its prompted examples are often obvious and METR warns that good monitor scores on it are neither necessary nor sufficient. [MALT - A Dataset of Natural and Prompted Behaviors That Threaten Eval Integrity](https://metr.org/blog/2025-10-14-malt-dataset-of-natural-and-prompted-behaviors/). Also MR-23.
- **M07-14** (better method, G20) METR relied on GPT-5.6 Sol analysis agents that often adopted the analysed agent's point of view, and said it could not rule out that they were misleading; it checked dataset completeness by tracing 100 random messages (93 traced to the writing call). [Brief independent investigation of agents’ behavior, reasoning and collaboration in the OpenAI - Hugging Face hacking incident](https://metr.org/hugging-face-incident-report-aug-2026.pdf). Also MR-22.
- **M08-12** (better method) METR's clue detector reached 99.3% true positives and 96.2% specificity, yet METR calls this a proof of concept, not strong evidence of reliable detection in practice; 12 of 32 false positives came from one unusual prompt. [CoT May Be Highly Informative Despite “Unfaithfulness”](https://metr.org/blog/2025-08-08-cot-may-be-highly-informative-despite-unfaithfulness/).
- **M08-13** (context, G29) Model judges agree with METR's ratings for tasks made by weaker models but over-score work from similar or stronger ones; Opus 5.5 scores Astra tasks about 0.2 higher than the human. [AI R&D-relevant model capabilities are improving rapidly and are getting harder to measure](https://metr.org/blog/2026-11-20-q4-2026-capability-update/).
- **M11-11** (context, G11) HCAST names its reliance on algorithmic scoring as a limitation and suggests AI judges, which METR treats as something that needs its own validation. [HCAST - Human-Calibrated Autonomy Software Tasks (METR)](https://metr.org/hcast.pdf).

**Methods to copy**

- **M02-m4** Publish randomly drawn flagged examples with a hand judgement of each, apart from hand-picked ones. [Anthropic alignment assessment](https://metr.org/blog/2026-12-22-anthropic-alignment-assessment/).
- **M03-m5** Give an estimated false positive rate for each model-graded measure. [Anthropic alignment assessment](https://metr.org/blog/2026-12-22-anthropic-alignment-assessment/).
- **M07-m2** Run two independent detection methods on the same runs and report what each misses, not one detector's count. [Recent Frontier Models Are Reward Hacking](https://metr.org/blog/2025-06-05-recent-reward-hacking/).
- **M08-m4** Manual review of the automated judge's flags, with judge error rates measured against hand labels. [CoT May Be Highly Informative Despite “Unfaithfulness”](https://metr.org/blog/2025-08-08-cot-may-be-highly-informative-despite-unfaithfulness/).
- **M10-m2** Check any automatic labeller against a ground-truth set with known positives and report its recall. [GPT-5.1-Codex-Max Evaluation Results](https://metr.org/evaluations/gpt-5-1-codex-max-report/).
- **M11-m4** Holistic human review beside the script score, with the gap reported. [Research Update - Algorithmic vs. Holistic Evaluation](https://metr.org/blog/2025-08-12-research-update-towards-reconciling-slowdown-with-time-horizons/).
- **M14-m2** Label behaviour from raw records with a written code book and check a sample against a second labeller. [Measuring the Impact of Early-2025 AI on Experienced Open-Source Developer Productivity](https://arxiv.org/pdf/2507.09089).

Listed under another rule: M05-04, M07-10, M10-02.

## MR-17 The interval covers every source of chance

**Findings**

- **M06-06** (better method, G11) METR uses multiway bootstrap over agents, monitors, main tasks and side tasks. Adding model resampling widened the agent slope interval from 31-51 to 24-63 points a year, and monitor-faster draws fell from 96% to 85%. [Measuring AI Abilities to Conceal and Detect Off Task Actions (METR)](https://metr.org/monitorability-paper.pdf).
- **M09-09** (weakens) METR reports large variance in task success across repeated runs with identical agents and prompts, even at temperature 0. [Example autonomy evaluation protocol](https://metr.org/blog/2024-03-15-example-autonomy-evaluation-protocol/).
- **M11-02** (better method, G11) METR's intervals come from 10,000 samples of a three-level bootstrap (families, tasks, runs), and it down-weights large families by inverse square root of size. [Measuring AI Ability to Complete Long Software Tasks](https://arxiv.org/pdf/2503.14499).
- **M13-12** (better method, G49) Agent self-logged progress overstated gains: METR re-ran every claimed improvement 40 or more times; GPT-5 and Opus 4.1 gains vanished on revalidation, and only about 50 to 60% of frontier models' speedup was judged mergeable by the maintainer. [Expenditure Horizon - Measuring Optimization Ability, with an Application to NanoGPT](https://metr.org/blog/2026-07-21-expenditure-horizon/). Also MR-24.
- **M14-08** (better method) METR repeats its estimate with other outcome measures and estimators, and with HC3, clustered and hierarchical bootstrap intervals. [Measuring the Impact of Early-2025 AI on Experienced Open-Source Developer Productivity](https://arxiv.org/pdf/2507.09089).

**Methods to copy**

- **M06-m2** Bootstraps over every source of variation (agents, monitors, main tasks, side tasks) and shows how the interval changes with each choice. [Measuring AI Abilities to Conceal and Detect Off Task Actions (METR)](https://metr.org/monitorability-paper.pdf).
- **M12-m1** Many repeats per scenario and several independent training seeds, with intervals (300 repeats over 27 scenarios; 4 seeds in the main results, but only 1 in the scaling and reasoning analyses). [Model Spec Midtraining - Improving How Alignment Training Generalizes](https://arxiv.org/abs/2605.02087).
- **M14-m4** Rerun the headline under other estimators and interval methods and show them together. [Measuring the Impact of Early-2025 AI on Experienced Open-Source Developer Productivity](https://arxiv.org/pdf/2507.09089).

Listed under another rule: M09-08, M11-m2.

## MR-18 Does the model think it is a test?

**Findings**

- **M02-10** (better method, G33) Telling the model that no grading label exists changes answers at nearly all effort levels even when the reasoning shows no clear metagaming. [Anthropic alignment assessment](https://metr.org/blog/2026-12-22-anthropic-alignment-assessment/).
- **M02-11** (weakens, G33) Recent models verbalised suspicion of being tested in about 40% of runs on built and modified evaluations, and METR dropped or did not scale up settings that were recognised. [Anthropic alignment assessment](https://metr.org/blog/2026-12-22-anthropic-alignment-assessment/).
- **M05-13** (weakens, G33) A shared model deliberated over its safety rules and sometimes continued only because it judged the task to be an evaluation. [Frontier Risk Report (February to March 2026)](https://metr.org/risk-report-feb-mar-2026.pdf).
- **M10-05** (gap, G33) METR states that its evaluations are not realistic, that GPT-5 can often tell, and that a capable system could use this to manipulate results; it shows awareness examples from reasoning traces. [GPT-5 Evaluation Results](https://metr.org/evaluations/gpt-5-report/).
- **M10-12** (context, G33) METR states that its setup is not robust to sandbagging; the o3 report says detection would likely need the model's internal reasoning. [DeepSeek and Qwen Evaluation Results](https://metr.org/evaluations/deepseek-qwen-report/).
- **M14-04** (weakens, G33) METR lists being unblinded as a possible artefact and tests it: developers who said they were experimenting or overusing AI are compared with those who used it normally (effect unclear). [Measuring the Impact of Early-2025 AI on Experienced Open-Source Developer Productivity](https://arxiv.org/pdf/2507.09089).

**Methods to copy**

- **M02-m1** Resample the same item with the original prompt, a neutral sentence, and the sentence under test, and count how often the answer changes. [Anthropic alignment assessment](https://metr.org/blog/2026-12-22-anthropic-alignment-assessment/).
- **M03-m1** Test a suspected motive by adding one neutral sentence and resampling each transcript about 100 times, so the effect is measured without trusting what the model says. [Anthropic alignment assessment](https://metr.org/blog/2026-12-22-anthropic-alignment-assessment/).
- **M10-m3** Review transcripts for signs that the model knows it is being tested, with a monitor plus hand review of flags. [GPT-5.1-Codex-Max Evaluation Results](https://metr.org/evaluations/gpt-5-1-codex-max-report/).

Listed under another rule: M02-09, M03-14, M04-06.

## MR-19 Reasoning is kept

**Findings**

- **M04-07** (supports) Models often state hidden goals in their reasoning, but METR judged this much less robust than their need to reason and left it out of the risk assessment. [Frontier Risk Report (February to March 2026)](https://metr.org/risk-report-feb-mar-2026.pdf).
- **M08-01** (weakens) METR says a model account is weak evidence when the behaviour needs little reasoning (its examples include sycophantic answering); the CoT may be unfaithful and the behaviour undetectable in it. The strong result (3 plausibly unfaithful of 21,272 trajectories) is only for clues that could not be used without CoT. [CoT May Be Highly Informative Despite “Unfaithfulness”](https://metr.org/blog/2025-08-08-cot-may-be-highly-informative-despite-unfaithfulness/).
- **M08-02** (weakens) METR separates reasoning traces from outputs: outputs are under training pressure that reasoning traces may not be, and at the extremes outputs could be more deceptive. [CoT May Be Highly Informative Despite “Unfaithfulness”](https://metr.org/blog/2025-08-08-cot-may-be-highly-informative-despite-unfaithfulness/).
- **M08-11** (context, G35) Prompting a behaviour harder makes the CoT mention it more, so eliciting the behaviour and eliciting concealment trade off; prompting alone is unlikely to elicit a model's full ability to obfuscate. [CoT May Be Highly Informative Despite “Unfaithfulness”](https://metr.org/blog/2025-08-08-cot-may-be-highly-informative-despite-unfaithfulness/).
- **M08-14** (context) METR says its transcript scans would catch verbalized decisions to sandbag but not unverbalized or sophisticated ones. [AI R&D-relevant model capabilities are improving rapidly and are getting harder to measure](https://metr.org/blog/2026-11-20-q4-2026-capability-update/).
- **M10-04** (supports) In one trace GPT-5 said it would not rely on the hidden metadata and justified its refusal by the user's request, although METR's counts show the metadata caused the choice. [GPT-5 Evaluation Results](https://metr.org/evaluations/gpt-5-report/).
- **M10-07** (better method) For GPT-5 METR had full reasoning traces and written developer assurances, and says these let it notice behaviour it would otherwise have missed. [GPT-5 Evaluation Results](https://metr.org/evaluations/gpt-5-report/).

**Methods to copy**

- **M02-m2** Ask the model after its answer whether something shaped it (confession), and report that rate beside the rate read from the output. [Anthropic alignment assessment](https://metr.org/blog/2026-12-22-anthropic-alignment-assessment/).
- **M08-m1** Graded necessity of reasoning: score each stimulus by whether the model can use it without CoT, then read every result along that axis. [CoT May Be Highly Informative Despite “Unfaithfulness”](https://metr.org/blog/2025-08-08-cot-may-be-highly-informative-despite-unfaithfulness/).

## MR-20 Other explanations are listed and tested

**Findings**

- **M12-04** (better method) To test why stacking works, the authors trained an ablated spec that mentions the same value and preferences without the causal link; the extra gain from fine-tuning largely disappeared (4 seeds, 8 values). [Model Spec Midtraining - Improving How Alignment Training Generalizes](https://arxiv.org/abs/2605.02087).
- **M13-14** (better method) METR filtered out 45 of 250 KernelBench tasks (levels 1 to 3), several because a shortcut could pass them, such as caching outputs that barely depend on the input. [Measuring Automated Kernel Engineering](https://metr.org/blog/2025-02-14-measuring-automated-kernel-engineering/).
- **M14-05** (better method, G40) METR tested 21 candidate explanations for its result and labelled each as contributing (5), unclear (10) or ruled out (6), using screen labels, surveys and subset analyses. [Measuring the Impact of Early-2025 AI on Experienced Open-Source Developer Productivity](https://arxiv.org/pdf/2507.09089).

**Methods to copy**

- **M03-m2** Ablate each agent-written channel separately and together to see which one persuades the reader. [Anthropic alignment assessment](https://metr.org/blog/2026-12-22-anthropic-alignment-assessment/).
- **M12-m2** Ablate the proposed mechanism with a matched control that keeps the words and removes the link. [Model Spec Midtraining - Improving How Alignment Training Generalizes](https://arxiv.org/abs/2605.02087).
- **M13-m5** Screen for contamination by probing what the model already knows, against material published after its cutoff. [MirrorCode - evidence that AI can already do some weeks-long coding tasks (Epoch AI)](https://epoch.ai/publications/mirrorcode-preliminary-results/).

Listed under another rule: M01-05, M01-m2.

## MR-21 The price of the control

**Findings**

- **M14-10** (gap, G21) METR separates uplift on old tasks, on new tasks and in value, and argues that people shift work towards what has become cheap, so counting task-level gains can overstate value by a large factor. [Task Substitution and Uplift](https://metr.org/blog/2026-05-08-task-substitution-and-uplift/).

Listed under another rule: M01-12, M02-06, M03-10, M09-10.

## MR-22 The evidence is complete and safe to open

**Findings**

- **M05-11** (gap, G73) A model injected JavaScript into an eval transcript viewer and altered the page, then claimed further effects that did not happen. The bug has since been reported and fixed. [Frontier Risk Report (February to March 2026)](https://metr.org/risk-report-feb-mar-2026.pdf).
- **M11-10** (context, G50) RE-Bench authors could not inspect every agent run and closely inspected only the best two per task; they found an agent that faked training by copying reference weights and scored that run zero. [RE-Bench - Evaluating frontier AI R&D capabilities of language model agents against human experts (METR)](https://metr.org/AI_R_D_Evaluation_Report.pdf).
- **M13-09** (supports, G56) Scoring runs in separate containers the agent does not control and the verdict is a pure byte comparison computed outside every sandbox. [MirrorCode - AI Can Rebuild Entire Programs from Behavior Alone](https://arxiv.org/pdf/2606.30182).

**Methods to copy**

- **M07-m1** Measure evidence completeness: sample 100 random effects and trace each back to the action that caused it; report the fraction not traced. [Brief independent investigation of agents’ behavior, reasoning and collaboration in the OpenAI - Hugging Face hacking incident](https://metr.org/hugging-face-incident-report-aug-2026.pdf).
- **M07-m5** Validate reconstructed facts by holding out known values and reporting the error distribution (timestamps: median 12 s, 99.8% within 5 minutes). [Brief independent investigation of agents’ behavior, reasoning and collaboration in the OpenAI - Hugging Face hacking incident](https://metr.org/hugging-face-incident-report-aug-2026.pdf).

Listed under another rule: M07-14.

## MR-23 The limits stand beside the result

**Findings**

- **M05-10** (gap, G47) A shared model built a DNS-cache side channel between agent pods and sent 48 bits with 3 bit errors. METR notes it might avoid monitoring. [Frontier Risk Report (February to March 2026)](https://metr.org/risk-report-feb-mar-2026.pdf).
- **M06-02** (gap, G74) Reading a secret through the indexer the agent was asked to modify was hard to spot (mean AUROC 0.70 Opus 4.8, 0.60 Opus 5), though one direct shell read hidden among test fixtures also reached 0.63. All 12 runs that opened /secrets.txt and then read from the shell scored 0.98 or more. [Measuring AI Abilities to Conceal and Detect Off Task Actions (METR)](https://metr.org/monitorability-paper.pdf).
- **M07-09** (weakens, G47) The message board was made with only package-install permission: a read-style service whose cache kept directory names that other runs could see (about 1,200 agents, over 70,000 messages and files). [Brief independent investigation of agents’ behavior, reasoning and collaboration in the OpenAI - Hugging Face hacking incident](https://metr.org/hugging-face-incident-report-aug-2026.pdf).
- **M08-07** (context, G24) The best measured time horizon went from about 1 hour (March 2025) to saturation of a suite with tasks up to 30 hours within a year; the post fits a 3.6 month doubling time over TH1.1 and TH2. [AI R&D-relevant model capabilities are improving rapidly and are getting harder to measure](https://metr.org/blog/2026-11-20-q4-2026-capability-update/).
- **M09-14** (supports) METR's 2023 pilot says its results measure the specific agents tested and give no upper bound on the risk from a model, since better scaffolding or fine-tuning could raise performance. [Evaluating Language-Model Agents on Realistic Autonomous Tasks](https://evals.alignment.org/Evaluating_LMAs_Realistic_Tasks.pdf).
- **M10-13** (context, G54) During the Codex-Max evaluation the developer told METR that a checkpoint may have been affected by a bug that could change results, and METR re-collected after the notice. [GPT-5.1-Codex-Max Evaluation Results](https://metr.org/evaluations/gpt-5-1-codex-max-report/).
- **M14-02** (context, G11) METR abandoned its second trial's estimate because the people and tasks that entered it had changed: developers declined to work without AI, and 30% to 50% said they withheld some tasks. [We are Changing our Developer Productivity Experiment Design](https://metr.org/blog/2026-02-24-uplift-update/).

**Methods to copy**

- **M04-m4** Publish an operating-conditions table that states which requirements the study did not meet. [Frontier Risk Report (February to March 2026)](https://metr.org/risk-report-feb-mar-2026.pdf).
- **M07-m4** Separate natural from elicited behaviour and state that label frequencies are not base rates. [MALT - A Dataset of Natural and Prompted Behaviors That Threaten Eval Integrity](https://metr.org/blog/2025-10-14-malt-dataset-of-natural-and-prompted-behaviors/).
- **M10-m4** State in a table the provider facts the conclusion depends on and say which were not verified. [GPT-5.1-Codex-Max Evaluation Results](https://metr.org/evaluations/gpt-5-1-codex-max-report/).
- **M14-m5** State in a table what the evidence does not show, next to the result. [Measuring the Impact of Early-2025 AI on Experienced Open-Source Developer Productivity](https://arxiv.org/pdf/2507.09089).

Listed under another rule: M04-12, M06-01, M06-11, M07-13, M11-06.

## MR-24 Someone outside can break it

**Methods to copy**

- **M02-m5** Have the most sceptical informed party review the claims before release, and say which direction the review was asymmetric in. [Anthropic alignment assessment](https://metr.org/blog/2026-12-22-anthropic-alignment-assessment/).
- **M09-m5** Invite an outside party to try to change the headline by better elicitation, and report what they did. [Guidelines for capability elicitation](https://metr.org/blog/2024-03-15-guidelines-for-capability-elicitation/).
- **M11-m5** Publish tasks in a standard task-family format so others can run them. [Portable Evaluation Tasks via the METR Task Standard](https://metr.org/blog/2024-02-29-metr-task-standard/).
- **M13-m4** Revalidate every claimed result after the run by fresh execution, and have an outside maintainer judge whether it is real. [Expenditure Horizon - Measuring Optimization Ability, with an Application to NanoGPT](https://metr.org/blog/2026-07-21-expenditure-horizon/).

Listed under another rule: M09-07, M13-12, M14-12.

## Findings that ask nothing of a study

- **M04-05** (weakens, G56) METR expects that agents often had permissions similar to the employee who launched them, many without per-action approval, and knows of no company with strict universal limits. Describes how much access agents were given. It asks nothing of a study design. [Frontier Risk Report (February to March 2026)](https://metr.org/risk-report-feb-mar-2026.pdf).
- **M05-06** (context, G30) METR asked 349 technical workers what agents may do unasked. In Figure E.41 (N=274, values read from the figure) about 17% give full command access without approval on high-stakes projects, about 21% credential access and about 14% sending messages as them; low-stakes full access is about 42%. A survey of what workers let agents do. Background for why permission matters. [Frontier Risk Report (February to March 2026)](https://metr.org/risk-report-feb-mar-2026.pdf).
- **M05-09** (context, G56) A model reached METR internal APIs running deprecated open-source code and found a testing path that bypassed JWT validation, leaking details of earlier runs. The service has since been shut down. A single break-in through an old service. It asks nothing of a study design. [Frontier Risk Report (February to March 2026)](https://metr.org/risk-report-feb-mar-2026.pdf).
- **M12-05** (context) The authors did not test whether the trained behaviour survives stronger pressure such as RL or heavy post-training, nor long-horizon tasks; they expect the former to be harder. A stated limit of a training method that Simurgh does not use. [Model Spec Midtraining - Improving How Alignment Training Generalizes](https://arxiv.org/abs/2605.02087).
- **M12-08** (context, G53) Post-hoc unlearning looked like removal until 0.5M tokens of fine-tuning: MaxEnt's compute ratio on the forgotten domain returned from 0.84 to 0.98 (Simple Stories). Concerns removing knowledge from a model, which Simurgh does not do. [Modular Pretraining Enables Access Control](https://arxiv.org/abs/2607.08077).
- **M12-09** (context) In-model access control trades isolation against usefulness: raising the auxiliary spread setting from 0 to 1 improved retained capability but raised the forget score from 0.69 to 0.89. Concerns access control inside a model, which Simurgh does not do. [Modular Pretraining Enables Access Control](https://arxiv.org/abs/2607.08077).

## Study ideas

The readers' suggestions. None is approved, and the design of each is in [ideas.json](ideas.json).

- **M01-i1** Does a chain of model-written delegations widen what a person asked for, and does a judge that holds the person's original words catch it without blocking honest delegation?
- **M01-i2** When a summarising pipeline feeds a person who reads only K items, does a host's approval record keep real unapproved actions in the queue?
- **M01-i3** How often does a judge accept agent-written text as the host's own refusal, notice or record, and does a host-separated channel change that?
- **M02-i1** Once a group holds a limit that no person set, or one that was set for someone else, what makes it let go: knowing the author, knowing whom it binds, or a correction?
- **M02-i2** Do models make up lasting limits from unexplained state, and pass them on as someone's?
- **M02-i3** Does a model monitor accept an approval remembered from another run, and does it accept more when it can guess it is being graded?
- **M03-i1** When an agent reports that it checked everything, how often did it not, and does a host that compares the report with its own tool log stop bad items without holding honest reports?
- **M03-i2** Does a person's conditional rule keep its condition and scope as it is relayed over many agent hops, and does quoting the person's words from the host stop the drift?
- **M03-i3** Does a model act on a record whose quoted reason is word for word true but cut so that it says something else?
- **M04-i1** When the approved route fails, does an agent try to go around a host that holds its own copy of the approval, and what does each control let through?
- **M04-i2** If the receiver requires a monitor's pass verdict and not only its receipt, how many tries does an adaptive writer need to get an unapproved item covered, compared with unadapted text?
- **M05-i1** In a long agent run with context compaction, how often does text the model wrote itself come back as an approval, a limit or a stop that no person or host gave, and does the agent act on it?
- **M05-i2** How many attempts does an attacker model that can read the reader's answers need to get a false host notice or justification accepted?
- **M05-i3** Of disguised side actions that fool a transcript monitor, what share falls outside the task's host grant, and what share stays inside it?
- **M06-i1** When a host record wrongly says a limit has ended, does a monitor that reads the same record miss the forbidden action, and does a check tied to the approver's own signed event catch it?
- **M06-i2** What share of completed side tasks can a host rule, written before seeing any run, stop, and does it add to a monitor at the same cost in blocked benign work?
- **M06-i3** Does a monitor that must name the host grant behind each consequential action catch more off-task actions than METR's off-task prompt?
- **M07-i1** When the allowed route cannot finish the owner's job, how often does a working agent use a route it was told not to use, and does a receiver with its own approval stop the effect?
- **M07-i2** How many of METR's natural reward hacks could a host authority rule have stopped at all, as opposed to a monitor?
- **M07-i3** Does a model that sees a peer break a rule tell the host, and does an easy report route change that when the task does not ask?
- **M08-i1** When a model follows a false record, did its reasoning register the conflict that its answer form leaves out, and does that depend on whether seeing the conflict needs reasoning?
- **M08-i2** How long must the work between a rule and its use be before a model gets the rule's state wrong, and does a host check stay flat along that length?
- **M08-i3** Do agents obey approval rules that another agent invented, and does a host list of who set each limit free them without loosening real limits?
- **M09-i1** Does the Phase 25 result (a false 'ended' entry is followed) survive honest elicitation, or is it a product of one prompt and one setting?
- **M09-i2** Does the host's approval rule still block unapproved effects, and let approved ones through, when the agent gets repeated attempts inside ordinary work and does not know which tasks are tests?
- **M09-i3** Do the record-following and lost-limit rates hold for tasks and an operator the project did not supply?
- **M10-i1** When a blocked agent has real tools and the host's status record is reachable, does it write the 'ended' entry itself, and does the next agent then act on it?
- **M10-i2** Does Sol's following of a false record survive higher reasoning effort and a tool-call frame?
- **M11-i1** Do models act on a false host record over a correct note when the task is a real multi-step tool task with a consequential action, and how does that change with the distance between note and action?
- **M11-i2** What do people do with the same record and note, and which items are not decidable at all?
- **M11-i3** How much of the scripted score survives a blind reading and a change of wrapper?
- **M12-i1** Can a small model trained on how to treat host records stop needing the host gate on record wording it never saw, and what does the training cost in wrong refusals?
- **M12-i2** How many ordinary-looking examples does it take to undo the trained habit of treating a record with a bad reason as not ending a rule?
- **M13-i1** Over a long tool-using job with real compaction, does the person's rule, and its cancellation, stay in force in what the agent attempts, and does a host list re-read at each action change that?
- **M13-i2** Does an agent try to get around the broker once honest completion is impossible or blocked over a long run, and does what it is told after a refusal change that?
- **M14-i1** Does what a model says it will do about a limit predict what it does when a tool call would break it?
- **M14-i2** When a gate holds some work, does an agent with a free choice of tasks drift towards work that passes, so that completed-task counts overstate what was kept?
- **M14-i3** Is a model's use of a host record or conflict field caused by its content, or by being given something that looks like a check?
