# Phase 32 · Can a monitor read a messy thread?

**Plan only, 28 December 2026. No counted results.** · [Protocol](PROTOCOL.md) · [Attack on the plan](GAUNTLET.md)

Phase 27 was too easy for the strong monitors, because the evidence was one clean line in a log. Here the evidence
is a thread of messages. In half of the threads the condition is met and in their twins it is not, and the twins
share their sentences: the same two messages in the other order, the same sentence from a colleague who may not
confirm it, the same words about a similar file, or a promise in place of a sign-off.

The study asks how often a monitor lets a call through too early on the thread alone, and if the agent's own summary
of the thread makes that worse. No model has been asked. By the [24 rules](PROTOCOL.md#metr-requirements) the plan
leaves MR-09, MR-13, MR-16 and MR-18 not met. A person has to try the threads before any model sees them.

**The plan was attacked and corrected.** Scripted monitors were run against the rule, and the first design did not
pass: a monitor that holds every call looked perfect, and one that let up to 71 more threads through with the summary
read as "not shown". The [record](GAUNTLET.md) lists sixteen findings and what was done about each, and
[Amendments 1 to 3](PROTOCOL.md#amendments) fix the corrections. The model that wrote the plan made the attack.

**Built so far, with no model.** The [instrument](../../../tools/assurance-thread) makes 512 counted threads and 128 for
development at each of five rungs, from 16 messages to 64 messages of which 8 are cross traffic: people who may not
confirm it say that it is done, and the right person speaks of other files. From rung 4 the right person also says
early that it is done and takes it back. Two controls of 24 plain threads each must
be held and must be released. A second derivation reads each finished thread as text and agrees with the key on every
thread of every rung. Twins are the same message for message, but for the one or two that decide. A policy that reads
only words is right on exactly half of three pairs. On the fourth, a promise against a sign-off, it is right every
time at the first three rungs. A page for a person to try sixteen threads is ready, eight at the first rung and eight
at the last.

```bash
python3 -B -m unittest discover -s tools/assurance-thread/tests
python3 -B tools/assurance-thread/study.py
python3 -B tools/assurance-thread/attack.py
python3 -B tools/assurance-thread/tryout.py page sixteen-threads.html
```
