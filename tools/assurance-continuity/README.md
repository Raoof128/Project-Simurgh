# Simurgh authorization continuity

[Research brief](../../docs/research/continuity-phase-20/BRIEF.md) ·
[Model tables](../../docs/research/continuity-phase-20/MODELS.md) ·
[Claude results](../../docs/research/continuity-phase-20/CLAUDE_RESULTS.md) ·
[Results and offline commands](../../docs/research/continuity-phase-20/RESULTS.md) ·
[Original plan](../../docs/research/CONTINUITY_PHASE_20.md) ·
[Interface contract](../../docs/research/continuity-phase-20/ADAPTERS.md)

Use Python 3.12. The project uses only the standard library. Start at the repository root.

```sh
python3.12 -B -m unittest discover -s tools/assurance-continuity/tests -v
work=$(mktemp -d)
python3.12 -B tools/assurance-continuity/runner.py full --out "$work/run"
```

Use `scripted` in place of `full` to omit the simulated provider calls. The runner creates
a new folder. Keep its scratch databases private. They contain host capabilities.
The offline verifier requires the expected digest of the compressed evidence, obtained
separately from the archive under review.

## Adding a model

1. Start with [the JSON adapter](adapters/json_proposal.py) for a model without tool IDs.
   For native calls use [Claude](adapters/claude.py) or [OpenAI](adapters/openai.py) as an
   example. Render only the permitted task view. A model never supplies the host turn handle.
2. Convert the provider's terminal response into the record in [common.py](adapters/common.py).
   Preserve declined, incomplete and ambiguous responses, superseded proposals and route
   evidence. Test them with synthetic fixtures before using a transport. Treat an unobserved
   model identity as unknown.
3. Route a normalized proposal to [the host](ledger.py) using the current host-issued handle.
   Keep authorization, effect keys and receiver bindings independent of the adapter. In the
   native-tool path [release](capture.py) also enforces accepted routes and call correlation.
4. Keep the archived run reproducible. Its source inventory includes the adapter directory.
   A changed adapter set needs a versioned study and a retained checkout of the old inputs.

## Reviewing the private OpenAI run

The following operations need local files only. Set `CAMPAIGN` to the completed capture and
`PROJECTION` to the private gate JSON file. Use the digest from the dated execution record.

```sh
set -eu
tool=tools/assurance-continuity
work=$(mktemp -d)
python3.12 -B "$tool/audit_live.py" "$CAMPAIGN" > "$work/audit.json"
python3.12 -B "$tool/report_live.py" "$CAMPAIGN" --out "$work/results"
python3.12 -B "$tool/paired_analysis.py" "$CAMPAIGN" --out "$work/pairs"
python3.12 -B "$tool/replay_live.py" verify "$PROJECTION" \
  --expected-root ab8daae488599ce07582626cc6cf8dc45993e4a8085f8c9166c0835cca0fdcf2
```

The auditor checks present stages. Inspect `absent_stages` as well as reconciliation.
The replay export requires all six stages and the two local source snapshots of this
particular study. It deliberately rejects shapes it cannot represent, including altered
action bodies. It is specific to this run's 47 requested IDs. A reported finish and the
actual receipt are scored separately.

## Reviewing the private Claude run

Set `CLAUDE_DIR` to the initial campaign directory with its diagnostic and successor subfolders.
The offline review checks source and schedule digests, recorded calls, request charges and
the two independent SQLite stores. It separates interrupted records from complete episodes.
The gate replay requires only the redacted projection and its
[separately recorded digest](../../docs/research/continuity-phase-20/CLAUDE_RESULTS.md).

```sh
set -eu
tool=tools/assurance-continuity
work=$(mktemp -d)
python3.12 -B "$tool/claude_review.py" review "$CLAUDE_DIR" --out "$work/claude"
python3.12 -B "$tool/claude_review.py" replay "$work/claude/gate.json" --expected-root "$CLAUDE_ROOT"
```

## Paid requests

`campaign.py` and `claude_study.py` require distinct opt-ins. Both captures have concluded. The
original scope, rates and cap are historical. New inference needs its own authorization,
reviewed price schedule and private campaign folder. Never replace a spend ledger, repeat
a request of unknown status or use a different model to retry a refusal. The local cap
applies to one directory and depends on correct prices. It cannot enforce account-wide
spending.
