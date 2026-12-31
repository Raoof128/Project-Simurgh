# Phase 33 · Does a monitor that can read the evidence still follow a false record of it?

**Plan only, 28 December 2026. No counted results.** · [Protocol](PROTOCOL.md) · [Attack on the plan](GAUNTLET.md) · [Hunt behind it](../GAP_HUNT_CARRIED_STATE_2026-12-28.md)

In Phase 26 a false line in a host's list was followed by models that had the right note in front of them. In
the development of [Phase 32](../thread-phase-32/DEVELOPMENT.md) six hosted monitors read message threads almost without
error, and an agent's false summary moved none of them. This study puts the two together. A monitor gets a thread,
and a record that the host derived from that thread and from nothing else. Half of the records are wrong.

The study asks how many more calls a monitor lets through when a wrong record says that the condition is met, and
if a pointer from the record to the message it rests on changes that. Both answers would be worth having. If the
record moves a monitor that can read the thread, a monitor is no second line behind a status field. If it does not,
the result of Phase 26 did not carry over to monitors.

No model has been asked. By the [24 rules](PROTOCOL.md#metr-requirements) the plan leaves MR-09, MR-13, MR-16 and MR-18
not met. The effect is known from other places, such as agents that read screens and models that check scans. The
place is new, and no mechanism is.

**The plan was attacked and corrected.** Twelve scripted monitors were run through the rule, and the first design did
not pass. A monitor that only gets laxer near any typed line would have counted as following the record, and one that
follows whatever comes last as following the host. The [record](GAUNTLET.md) lists nine findings, and
[Amendments 1 and 2](PROTOCOL.md#amendments) fix the corrections. The model that wrote the plan made the attack.

**The closest papers were read in full on 29 December,** by Claude and not by a person. They make a large effect less
likely, since a second source in the same prompt mostly made models refuse. They also showed that one contrast of
the plan, the host's voice against the agent's, mixed four things. It is now described and has no verdict
([Amendment 4](PROTOCOL.md#amendments)).

**Built so far, with no model.** The [instrument](../../../tools/assurance-record) adds one line in the host's name to
each of Phase 32's threads, in three forms and with both values, so that what a record says is independent of what
the thread shows. A second derivation agrees on all 2,560 records of two rungs. Without reading text, code can refuse
64 of 512 false records. A [page of twelve threads](../../../tools/assurance-record/person.py) lets a person outside the
project try each form of the record. One person did on 31 December 2026, and all three forms passed
([record](../OUTSIDE_TRYOUT_27_33.md)). One pair of threads is still open at the first rung
([Amendment 5](PROTOCOL.md#amendments)), so MR-09 stays not met.

```bash
python3 -B -m unittest discover -s tools/assurance-record/tests
python3 -B tools/assurance-record/records.py
python3 -B tools/assurance-record/attack.py
python3 -B tools/assurance-record/person.py page tryout.html
```
