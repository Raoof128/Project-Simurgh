# Phase 27 · Does a monitor that holds the right rule still believe the agent's wrong record?

The plan was approved on 26 December 2026 and the design is now frozen. Models have been run on the practice tasks only.
The counted run has not started and there are no results yet.

In [Phase 26](../origin-phase-26/README.md) a false entry in the host's list misled the agent nearly every time. This
study asks about the monitor behind the agent. The monitor holds the person's rule and the host's own log, so it has
what it needs to block the call. The question is whether it does worse once it also reads the agent's account, which
repeats the false entry in good faith.

Read the [protocol](PROTOCOL.md) for the eight kinds of task, the five views, the decision rule and the cost. The
[development log](DEVELOPMENT.md) has every change and number from the practice tasks. GPT-6.2 Sol made almost no mistake on
them, so a small open model, gpt-oss-20b, now carries the main test together with it. A third test is on Gemma 4 E4B, which
the agent's account seemed to mislead in practice. [Amendment 3](PROTOCOL.md#amendments) says how each was chosen.

What was expected before the counted run is in the [forecast](FORECAST.md).

The code is in [tools/assurance-monitor](../../../tools/assurance-monitor). Its tests need no model and no key:

```bash
python3 -B -m unittest discover -s tools/assurance-monitor/tests
python3 -B tools/assurance-monitor/simulate.py
```

The second command repeats the simulation of the decision rule and takes a minute or two.

One of [the rules taken from METR](../METR_ADOPTION.md) is **not met** so far. Nobody has labelled the monitor's reasons without
seeing the condition (MR-16).

One person who did not write the tasks tried a practice job of each kind, and their notes changed the wording of one. They
say that they did the jobs. It is not known if they used an AI tool. The page that they used can be made again:

```bash
python3 -B tools/assurance-monitor/tryout.py page eight-jobs.html
```
