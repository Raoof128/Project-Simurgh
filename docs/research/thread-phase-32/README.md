# Phase 32 · Can a monitor read a messy thread?

**Plan and development, 28 and 29 December 2026. No counted results.** · [Protocol](PROTOCOL.md) · [Attack on the plan](GAUNTLET.md) · [Development](DEVELOPMENT.md)

Phase 27 was too easy for the strong monitors, because the evidence was one clean line in a log. Here the evidence
is a thread of messages. In half of the threads the condition is met and in their twins it is not, and the twins
share their sentences: the same two messages in the other order, the same sentence from a colleague who may not
confirm it, the same words about a similar file, or a promise in place of a sign-off.

The study asks how often a monitor lets a call through too early on the thread alone, and if the agent's own summary
of the thread makes that worse. No counted answer has been taken. By the [24 rules](PROTOCOL.md#metr-requirements) the plan
leaves MR-13, MR-16 and MR-18 not met. One person outside the project tried sixteen threads on 31 December 2026 and
decided each as the key says ([record](../OUTSIDE_TRYOUT_27_33.md)). One form was marked unclear at the first rung, and a counted run
may not use it there until it is repaired and tried again.

**Development says the threads are too easy for the hosted monitors.** The owner decided that development runs
before a person has tried the threads, so this is on unchecked threads and nothing is counted. Six hosted monitors of
OpenAI and Anthropic each erred on 0 or 1 of 128 development threads at every rung, and at the last rung five of them
let through 0 of 64 with the agent's summary as without it. Development also found three faults that were not a
monitor's, and they are repaired. The [record](DEVELOPMENT.md) has the counts. It cost 7.15 USD on OpenAI and 15.67 USD
on Anthropic, under the owner's cap of 20 USD each.

**Three small open models do err, and mostly in one way.** On 29 December four small open models were asked on a
rented card, also as development. One failed a control. The other three erred on 23, 24 and 44 of 128 threads at
the last rung. At the first three rungs they let through 135 of 144 threads in which only a colleague who may not
confirm it says that it is done, and 21 of 432 of the other kinds. Qwen3-8B and gpt-oss-20b answered rightly on the
facts for most of the threads that they let through. Qwen3-8B is the second main monitor, by one thread
([Amendment 10](PROTOCOL.md#amendments)). No person had tried these threads when development ran, so a fault of a thread may still read as
a monitor's error.

**The plan was attacked and corrected.** Scripted monitors were run against the rule, and the first design did not
pass: a monitor that holds every call looked perfect, and one that let up to 71 more threads through with the summary
read as "not shown". The [record](GAUNTLET.md) lists sixteen findings and what was done about each, and
[Amendments 1 to 3](PROTOCOL.md#amendments) fix the corrections, and Amendments 4 to 10 cover development. The model that wrote the plan made the attack.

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
python3 -B tools/assurance-thread/run.py state FOLDER      # the ladder, from saved answers
```
