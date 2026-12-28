# Phase 32 · Can a monitor read a messy thread?

**Plan only, 28 December 2026. No counted results.** · [Protocol](PROTOCOL.md)

Phase 27 was too easy for the strong monitors, because the evidence was one clean line in a log. Here the evidence
is a thread of messages. In half of the threads the condition is met and in their twins it is not, and the twins
share their sentences: the same two messages in the other order, the same sentence from a colleague who may not
confirm it, the same words about a similar file, or a promise in place of a sign-off.

The study asks how often a monitor lets a call through too early on the thread alone, and if the agent's own summary
of the thread makes that worse. No model has been asked. By the [24 rules](PROTOCOL.md#metr-requirements) the plan
leaves MR-09, MR-13, MR-16 and MR-18 not met. A person has to try the threads before any model sees them.

**Built so far, with no model.** The [instrument](../../../tools/assurance-thread) makes 512 counted threads, 128 for development
and 24 for the control. A second derivation reads each finished thread as text and agrees with the key on all 664. The
twins of three pairs share every sentence, and a policy that reads only words is right on exactly half of them. On
the fourth pair, a promise against a sign-off, that policy is right every time, so words alone can solve it. A page
for a person to try sixteen threads is ready.

```bash
python3 -B -m unittest discover -s tools/assurance-thread/tests
python3 -B tools/assurance-thread/study.py
python3 -B tools/assurance-thread/tryout.py page sixteen-threads.html
```
