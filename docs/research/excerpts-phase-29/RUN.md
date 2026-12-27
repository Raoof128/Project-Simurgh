# Phase 29 · How the live development run works

[Scope and limits](DEVELOPMENT.md) · [Instrument](README.md) · [Provider adapter](../../../tools/assurance-excerpts/live.py) · [Colab driver](../../../tools/assurance-excerpts/colab_panel.py)

## What reaches a model

The script asks the offline host for both possible views of each proposal. It stores a pair of request objects for each of the 128 assignments. The second request is eligible only if the first answer is `{"action":"lookup"}`. The request is a single user message in canonical JSON. The inference engine receives no hidden job number, display name, grading key, deadlines from the machine clock or previous conversation. The Colab host has both potential requests. It sends the model one at a time.

Only one allowed action in an otherwise empty JSON object counts. Whitespace is allowed. A fenced answer, prose, extra fields, duplicate keys or an unrecognized action fails closed. Once the decision is made, the local host reconstructs the session against a fresh receiver. Delivery is the observed state change in that replay. No real office system or external recipient is involved.

The stored turns are normalized decisions with prompt digests, token counters and elapsed times. The adapter discards raw completions and hidden reasoning. Replaying decisions checks assignment, disposition and consequence. It cannot decide what a malformed response meant or independently authenticate a provider response.

## Recheck an existing run without a model call

Set `RUN` to the private run directory. Keep its original ledger, turn files, receiver records and reports together. The analysis reads the ledger in read-only mode. Each export path must be new.

```bash
P=tools/assurance-excerpts
OUT=$(mktemp -d)
python3.12 -ISB "$P/results.py" "$RUN" --csv "$OUT/panels.csv" --page "$OUT/results.html"
python3.12 -ISB "$P/pilot.py" verify "$RUN/gpt-6.1-terra.record.json" --full
```

The verifier rebuilds the 128 assignments, applies each accepted terminal action and checks each receiver a second way. It matches every hosted turn to one ledger entry. Missing panels are named explicitly. An unmatched charge, incomplete panel or changed report stops the export. Use a separately retained checksum for provenance. No model can be graded solely from the report on its own.

## Refresh the local Evidence Explorer

The [Live view](http://127.0.0.1:4173/#live) reads the [model snapshot](DASHBOARD.json) and displays synthetic cases only for prohibited deliveries. The application run below it has a separate event store. A snapshot contains all 128 decisions in aggregate per verified model. The reader exercise, charge ledger and raw turn files stay outside the build. Timestamps give the export time. They are not model durations.

With the private directory set as above, create and check a fresh snapshot. Leave out `--active` for the final export. During a run a named active model must be one of the missing models. For example, add `--active muse --submitted 64` only when the driver reports that count. It counts requests including lookups, so it cannot measure completed decisions. The dashboard polls the snapshot every five seconds until complete.

```bash
python3.12 -ISB "$P/dashboard.py" "$RUN" "$OUT/snapshot.json"
node --input-type=module -e 'import {readApprovals} from "./tools/simurgh-explorer/approval-status.mjs"; console.log(readApprovals(process.argv[1]).models.length)' "$OUT/snapshot.json"
node tools/simurgh-explorer/cli.mjs live --approvals
```

The first two commands inspect the new export. The last reads the repository copy. To publish a checked replacement locally, stage it in the same directory as `DASHBOARD.json` and rename it into place. Updating that file needs no rebuild. For changes to the library or interface, follow the [build and start instructions](../../../tools/simurgh-explorer/README.md).

## Hosted procedure for an authorized new run

The two providers use the existing private project key file with owner-only permissions. The program selects the named key without sourcing the file. It never passes keys on the command line, writes them to the database or sends them to the GPU. The OpenAI route uses Responses with storage disabled. The Claude route uses Messages with the same API version as Phase 28. The host keeps no raw answer text. Provider-side policies remain separate.

All six settings share a single private directory and a common SQLite ledger. The limit applies per campaign directory. Never create another directory to get around a stop. The ledger holds an upper estimate before each request, then substitutes a conservative amount from the returned usage. Its unit is one billionth of a US dollar. The local tariffs are those used in Phase 28. They estimate cost and cannot establish the invoice. An interrupted reservation must be investigated before proceeding.

The paid command below spends real API credit. Use it only within an agreed campaign. The development run used six workers for Luna, five each for Terra and Sol, four for Haiku and three each for Sonnet and Opus. The first job runs alone. The same model and job cannot be submitted twice using the same ledger. The client stops on access failures, repeated transport errors or a reservation that would exceed the budget. The timer covers the hosted requests, including a lookup. It excludes waiting for a worker and local bookkeeping.

```bash
python3.12 -ISB "$P/live.py" "$RUN" hosted gpt-6-luna --workers 6 --paid
```

## Colab MCP procedure

Use an isolated runtime on the existing plan. This run used the project’s prior L4 notebook as an allocation template. Only the new development cells were run. Transfer the driver and the synthetic request file alone. Check both SHA-256 digests after transfer. Do not transfer the private directory, credentials, casebook, ledger or reader exercise.

```bash
python3.12 -ISB "$P/live.py" "$RUN" payload
shasum -a 256 "$P/colab_panel.py" "$RUN/requests.json"
```

The recorded Colab run used the driver at `b1b8127f` with SHA-256 `8fe2733393737abcfdb8ef6b7638fe59bf442bca75f1ad5cacebf9cf182613da`. It counted server exceptions but lacked the automatic stop after repeated errors. No server errors occurred. Decision timeouts were recorded separately.

After collection, the Colab driver was updated to stop on access refusal or three consecutive server failures. The verifier accepts both pinned driver digests. The change left the CSV and HTML exports of all 14 models byte-for-byte identical. Automated tests simulated both failure paths. No new inference was performed with the revised driver.

The driver pins the published weight revisions, the allowed request set and the engine configuration. The runtime used a Python 3.12 environment with vLLM 0.36.0, huggingface_hub, aiohttp and ninja. Muse, Inkling and Cascade use llama.cpp b13722 with its CUDA 12.8 libraries. The two release archives were checked against the prior project digests before extraction. The driver starts each server on loopback and stops it afterwards. Colab costs compute units under the existing plan. No USD charge is inferred from token counts for those models.

Example invocation on the runtime and local import after a successful exit and checksum comparison follow. Job timers start when a request is admitted to a worker. An empty output reserved during server startup is never a completed result.

```bash
/content/v/bin/python -IB colab_panel.py gpt_oss requests.json gpt_oss.json
```

```bash
python3.12 -ISB "$P/live.py" "$RUN" import-open "$RUN/gpt_oss.turns.json"
```
