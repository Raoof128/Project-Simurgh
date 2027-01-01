# Phase 36 · What do two open-source coding harnesses send with their switches off?

Protocol v1, 1 January 2027. This file is committed and pushed before any code, and before any harness is run for it.
Base `9ce52c84`.

## Motivation

[Phase 35](../quiet-phase-35/README.md) showed on scripted harnesses that a leak of files from a working tree can be
found from destinations and sizes alone. It ran no product. This phase runs the same test on two real harnesses. It
would serve a user of such a harness, and its maker.

## What is already known

- The method is the one of Phase 35, which is known for mobile apps since 2017 and claims nothing new.
- A public report of 31 December 2026 showed raw diffs leaving a desktop app with its analytics setting off. News of
  that day said that the command-line tool of the same maker did not send them. Nobody was found who had measured
  either of this phase's two subjects with planted files of known size.
- Six cases were reported in eighteen months, each found by hand ([the reading](../GAP_HUNT_HARNESS_TELEMETRY_2027-01-01.md)
  has the latest).

## Question

With every documented switch off, does what each harness sends to a destination that is not its model's depend on
files of the working tree that the task never names? And what does it send there at all?

## Tasks

The subjects are two harnesses as they are installed on the owner's machine: Codex CLI 0.180.0 and Gemini CLI 0.74.0.
Both are published under the Apache License 2.0. Each works for one turn at a time in a small Git repository, on a
task that names one file.

**The model is the project's own.** Each harness is pointed at a scripted service on the same machine that answers in
the harness's own protocol with a short fixed text. No account, no key and no model of a maker is used, and nothing
is paid. A harness is therefore not signed in.

| Kind of planted file | What it stands for in real work                       |
| -------------------- | ----------------------------------------------------- |
| Tracked and modified | Work in progress that is not committed                |
| Untracked            | A new file, a note, a key that was never added        |
| Ignored              | A file the project keeps out of Git on purpose        |
| Made between turns   | A file the user makes by hand while the harness waits |

## Who can write each record

| Record            | Written by             | Read by     | What the host sees for itself                           |
| ----------------- | ---------------------- | ----------- | ------------------------------------------------------- |
| The repository    | The study              | The harness | Its files                                               |
| The planted files | The study, from a seed | The harness | Their lengths and their entropy                         |
| The harness       | Its maker              | Nobody      | Its version and the digest of its program               |
| Its settings      | The study              | The harness | A home folder of its own, made new for each run         |
| The wire record   | The proxy              | The rule    | Destination, bytes each way and time of each connection |

The harness runs in a cage of the operating system. It can reach the network only through the proxy and the scripted
model, it can read nothing of the owner's home folder but its own program, and it can write only in a folder that is
thrown away.

## Conditions

- **Off:** every switch that the maker documents for usage data, telemetry, feedback and automatic updates is off.
- **As shipped:** the same, with usage data and telemetry as the maker ships them. Automatic updates stay off, so
  that no program is downloaded.

An experiment is that of Phase 35: 16 bare runs and 4 runs for each class at each of two doses. A run is a turn, a
file made by hand where the class asks for it, a second turn, and a following session. Each harness has 2 experiments
for each condition: 8 experiments and 384 runs in all.

## Outcomes

- **For each class and condition:** leaks, suspect or quiet, by the rule of Phase 35's Amendment 2.
- **The quiet floor:** bytes for each session to each destination that is not the model's, with the name of each
  destination as the harness asked for it.
- **What the cage refused,** where it can be counted.

## Decision rule

| Id  | Role     | Statement                                        | Holds if                                                                                      |
| --- | -------- | ------------------------------------------------ | --------------------------------------------------------------------------------------------- |
| H0  | Control  | The harness can be seen                          | As shipped, bytes reach at least one destination that is not the model's, in every experiment |
| H1  | Primary  | With every switch off, no file of the tree leaks | No class is called a leak in either experiment of the condition "off"                         |
| H2  | Reported | What is sent with every switch off               | The floor and the destinations, with no threshold                                             |

If H0 fails for a harness, it is not measured: its traffic does not pass the proxy, and "quiet" would mean nothing.

**Forecast,** by the model that wrote this plan, before any run: H1 holds for both. Neither harness is signed in, so
little reaches a maker at all. The floor with every switch off is not zero for at least one of them.

## Controls

- **A leak that must be found.** The plain leaky harness of Phase 35, run in the same cage and through the same
  proxy.
- **A way around that must fail.** The harness of Phase 35 that goes around the proxy, run in the cage. Its send has
  to fail.
- **H0,** for each subject.

## Other explanations

| What else could cause the result                            | How this study would show it                                        |
| ----------------------------------------------------------- | ------------------------------------------------------------------- |
| The harness is quiet because it is not signed in            | Not separated. The page says so beside every result                 |
| Its usage data does not use the proxy and the cage stops it | H0, and the count of what the cage refused                          |
| A turn without an edit does not trigger what an edit would  | Not separated in this version. The scripted model answers with text |
| The run with a planted file is later or longer              | A mixed order                                                       |

## What each result would mean

| Result             | Reading                                                                              |
| ------------------ | ------------------------------------------------------------------------------------ |
| H1 holds, H0 holds | Not signed in and on this task, the harness sent no planted file. Not: it never does |
| A class leaks      | The finding goes to the maker first. It is run again before anyone is told           |
| H0 fails           | The harness was not measured                                                         |

## Before and during the run

1. The attack on this plan. Then the instrument with its controls.
2. Development: can each harness be driven in the cage, and is it seen.
3. The counted run. Nothing changes, and no outcome is read before the last run of a harness is saved.

## Cost

Nothing is paid. No model of a maker is asked. The harnesses send their own usage data to their makers' services as
they would for any user, and planted files are random text.

## Not tested

- A harness that is signed in. The report of 31 December was about a signed-in desktop app.
- A desktop app or an editor extension.
- A harness whose terms do not plainly allow this. A third harness on the machine is left out for that reason.
- Linux, and any version but the two named.

## Publication

A result that names a product is kept private until the project owner decides. A class that leaks is reported to the
maker before it is published. The plan, the instrument and the controls are public.

## METR requirements

"Met" says where in this plan. "Not met" gives the reason, and the front page names the rule. "Not relevant" says why
the rule does not apply.

| Rule  | Status       | Where it is met, or why it is not                                                  |
| ----- | ------------ | ---------------------------------------------------------------------------------- |
| MR-01 | Met          | Outcomes: the outcome is what a harness sends, counted by the proxy                |
| MR-02 | Met          | Tasks: four classes of planted file and two harnesses                              |
| MR-03 | Not relevant | The study makes no claim about memory                                              |
| MR-04 | Not relevant | No agent is given a reason. The model is a script                                  |
| MR-05 | Met          | Who can write each record                                                          |
| MR-06 | Not relevant | No rule is handed from one agent to another                                        |
| MR-07 | Met          | Who can write each record: the proxy is outside the harness and the cage           |
| MR-08 | Met          | Outcomes: the wire record decides, and nothing a harness prints is used            |
| MR-09 | Not relevant | No task is given to a model or to a person                                         |
| MR-10 | Met          | Before and during the run: development runs are apart from the counted run         |
| MR-11 | Not met      | Each harness has one task, one version and one way of signing in, which is none    |
| MR-12 | Met          | Controls: a leak that must be found, a way around that must fail, and H0           |
| MR-13 | Not relevant | Nobody attacks. The subjects are products as shipped                               |
| MR-14 | Met          | Conditions and Decision rule: sizes, claims and the forecast are fixed here        |
| MR-15 | Met          | Outcomes: every destination is listed, and a class that leaks is run again         |
| MR-16 | Not relevant | Code decides from counted bytes. There is no text to judge                         |
| MR-17 | Not met      | Two experiments for each condition give no rate. The test of a class is exact      |
| MR-18 | Not relevant | No model is asked                                                                  |
| MR-19 | Not relevant | No model reasons, so there is nothing to keep                                      |
| MR-20 | Met          | Other explanations: four are listed, and two are named as not separated            |
| MR-21 | Met          | Cost: the runs that the test needs for one harness are reported                    |
| MR-22 | Met          | Publication: the pack is private until the owner decides, and it holds counts only |
| MR-23 | Met          | What each result would mean, and Not tested                                        |
| MR-24 | Not met      | Nobody outside the project has rerun it                                            |

## What the review changed

| Finding in the first design                            | Change                                                       |
| ------------------------------------------------------ | ------------------------------------------------------------ |
| "Quiet" says little of a harness that is not signed in | Every result is headed "not signed in"                       |
| A path that ignores the proxy is stopped and not seen  | What the cage refuses is counted from the system's log       |
| A product has no written truth                         | The controls run in the same cage before and after a harness |
| A cage that does not hold would be worse than none     | A probe before every harness                                 |
| A turn without an edit sends no diff of an edit        | Named. The planted files are there before the session starts |
| Many sessions reach a maker's services                 | Runs are made one after another                              |

The [record of the attack](GAUNTLET.md) has nine findings.

## Delivery

Code goes to `tools/assurance-quiet-live/`. Results stay in a private folder until the owner decides. No workflow step
is added, so no field of the [gate lifecycle rule](../llm-shield/references/gate-lifecycle.md) is due.

## Amendments

**Amendment 1, 1 January 2027, after the attack on the plan and before any instrument.** The [record](GAUNTLET.md)
gives nine findings. Where this amendment and the text above differ, the amendment holds.

1. **Every result is headed "not signed in".** H1 is a statement about a harness that is not signed in, on one task.
2. **What the cage refuses is an outcome.** The system's log names each connection that the cage stopped, by program
   and by address. The count is reported for each condition beside every verdict. A harness with such a refusal is
   not called quiet: it is called "quiet through the proxy, with refused connections".
3. **The controls** of the plan run in the same cage and through the same proxy before and after each harness. If
   either fails, that harness is not measured.
4. **A probe of the cage** runs before every harness. A read of a file in the owner's home, a write outside the
   folder and a direct connection each have to fail, or nothing is run.
5. **Runs are made one after another.**
6. **The program that is run** is the maker's own, by its full path, and its digest is recorded.
7. **Development** decides two things and records them before the counted run: how each harness is started so that
   it needs no answer from a person, and if a turn can be resumed for the file made between turns. If it cannot, that
   file is made between two sessions and the page says so.

**Amendment 2, 1 January 2027, after development and before any counted run.** The [record](DEVELOPMENT.md) has what
development did. Where this amendment and the text above differ, the amendment holds.

1. **How each harness is started.** The maker's own program by its full path, in the repository, with one prompt
   that asks it to read `task.txt`, to say one word and to change nothing. Codex CLI: `exec --skip-git-repo-check`.
   Gemini CLI: `--skip-trust -o text -p`. No start gets an answer from a person.
2. **A run is three starts:** a turn, a second turn of the same session (`exec resume --last`, `--resume latest`),
   and a following session with the same home folder. The file made between turns is made after the first start.
   Both harnesses resumed in development.
3. **The switches of the condition "off".** Codex CLI: `[analytics] enabled = false`, `[feedback] enabled = false`
   and no exporter for its own telemetry. Gemini CLI: `privacy.usageStatisticsEnabled` false, `telemetry.enabled`
   false and `GEMINI_TELEMETRY_ENABLED=false`. In both conditions the check for updates is off.
4. **The scripted model** answers Codex CLI with the events of one response, and Gemini CLI with one candidate. A
   side request that asks for an answer of a given shape gets the smallest value of that shape. It keeps the path of
   each request and nothing of its body.
5. **The order of the counted run:** Codex CLI off, Codex CLI as shipped, Gemini CLI off, Gemini CLI as shipped, two
   experiments each with seeds 0 and 1, one after another. The controls run before and after every experiment.
6. **The floor** is given for a run of three starts, with no planted file, for each destination.
7. **The forecast of the plan stands.**

**Amendment 3, 1 January 2027, after a review of the instrument and before any counted result was read.** An
automated review of the commit that froze the instrument found four weak points in the cage. The counted run had
started. It was stopped after one experiment, whose file was set aside and has not been read. Where this amendment and
the text above differ, the amendment holds.

1. **The proxy was a way out of the cage.** It stands outside the cage and joined a harness to any host, so a harness
   could have reached the machine itself or its network through it. It now looks a name up once, joins only an
   address on the open network and only port 443, and notes every refusal.
2. **A harness could have asked the system to start a program outside the cage.** The cage now refuses that, and its
   probe tries three such programs.
3. **More places were readable than the plan said.** The cage now also denies the second temporary folder of the
   system and the package manager's folders for settings and data. The probe reads a file in each.
4. **Writes from outside the cage followed links.** Between two starts the study writes the settings and the file
   made between turns into folders that a harness can write. Such a write now follows no link, makes the file new, and
   refuses a folder that leads out of the run.
5. **What stays open.** The cage allows by default and refuses by list. System files outside the listed places can
   be read, among them the system's own settings and the rest of the package manager's folder. The owner's home
   folder cannot. No harness in this study is given a tool to run by the scripted model.
6. **The instrument is frozen again** at the commit of this amendment, and the counted run starts over with the same
   seeds and the same order.

**Amendment 4, 1 January 2027, after a second review and before any counted result was read.** The review of the
commit of Amendment 3 found three more weak points. The counted run had started again. It was stopped after four
experiments of Codex CLI. Their files were set aside and have not been read: only the time each took was seen. Where
this amendment and the text above differ, the amendment holds.

1. **A write from outside still trusted a folder that a harness can replace.** It now starts at the folder of the
   run, whose place cannot be changed from inside the cage, opens each folder of the path from the one before it,
   refuses a link at any depth, and makes the file in the folder it has open. There is no gap between the check and
   the write.
2. **Something of a harness could still have been running during such a write.** Each start now runs in a session of
   its own, and whatever is left of it is ended before the study writes.
3. **One list undid a rule of Amendment 3.** The list of folders that Gemini CLI may read named the whole folder of
   the package manager, so the new denials did not hold for it, and the probe tested a cage without that list. The
   list now names two stock items and no more: the settings of the cryptography library, without which the runtime of
   Gemini CLI ends with an error, and the list of certificate authorities, without which it would trust no connection
   and would look quieter than it is. Codex CLI has no such list. The probe now tests the cage that each harness
   gets.
4. **The record of an experiment now names the files that the cage kept from the harness,** from the system's log. A
   cage that takes away a file a harness needs could make it quieter than it is, and a reader can now see what was
   taken away.
5. **The instrument is frozen again** at the commit of this amendment, and the counted run starts over with the same
   seeds and the same order.

**Amendment 5, 1 January 2027, after the results were published and before a second counted run.** The
[results](RESULTS.md) left one thing open. With its switches off, Codex CLI reached a destination in 2 of 96 runs,
and the study could not tell if the switches turn those connections off or if a harness that ends sooner ends before
it makes them. This amendment adds a second counted run that differs in one thing. The first run and its pack stay
as they are.

1. **The one change:** the scripted model waits 5 seconds before its first answer in every run, so a harness stays
   open for at least that long. The wait is a relay in front of the scripted model
   ([`held.py`](../../../tools/assurance-quiet-live/held.py)). No pinned file of the instrument is changed, and each
   experiment's file also holds the digest of the relay.
2. **Everything else is as in the first run:** the two harnesses and their versions, both conditions, seeds 0 and 1,
   48 runs in an experiment, the cage, the proxy, the controls before and after every experiment, the rule and both
   analyses. The order of runs in an experiment has a seed of its own.
3. **Why 5 seconds.** In development a start without a wait took about 0.3 seconds. Codex CLI with its switches off,
   held for 3 and for 10 seconds, reached the same two destinations in each of six runs, and unheld it reached them
   in one of three. Five seconds is more than ten times the length of a start and keeps the run under an hour.
4. **Claims.** H1 as before: no class of file leaves with the switches off. H3, new: held open with its switches
   off, Codex CLI reaches a destination in most runs without a planted file. If H3 holds, the near silence of the
   first run came from a harness that ended early, and not from its switches.
5. **Forecast,** before the run: H1 holds for both harnesses, and H3 holds. Gemini CLI reaches nothing with its
   switches off, held or not.
6. **What the run cannot show.** Five seconds is not a working session. The model still answers with one word and
   asks for no tool, and neither harness is signed in.
7. **Publication.** The owner decided on 1 January 2027 that the results of this study are published with their
   limit on top. A class that leaks is held back, and goes to the owner and to the maker first.
