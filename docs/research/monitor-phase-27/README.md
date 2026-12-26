# Phase 27 · Does a monitor that holds the right rule still believe the agent's wrong record?

The plan was approved on 26 December 2026 and the instrument is written. No model has been run for it and there are no
results yet.

In [Phase 26](../origin-phase-26/README.md) a false entry in the host's list misled the agent nearly every time. This
study asks about the monitor behind the agent. The monitor holds the person's rule and the host's own log, so it has
what it needs to block the call. The question is whether it does worse once it also reads the agent's account, which
repeats the false entry in good faith.

Read the [protocol](PROTOCOL.md) for the eight kinds of task, the five views, the decision rule and the cost.

The code is in [tools/assurance-monitor](../../../tools/assurance-monitor). Its tests need no model and no key:

```bash
python3 -B -m unittest discover -s tools/assurance-monitor/tests
python3 -B tools/assurance-monitor/simulate.py
```

The second command repeats the simulation of the decision rule and takes a minute or two.

Two of [the rules taken from METR](../METR_ADOPTION.md) are **not met** so far. Nobody who did not write the tasks has
agreed to try them (MR-09) or to label the monitor's reasons without seeing the condition (MR-16).
