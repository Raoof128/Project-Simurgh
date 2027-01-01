# Phase 36 · Results of the second run, held open

1 January 2027. [Front page](README.md) · [Results of the first run](RESULTS.md) ·
[Amendment 5](PROTOCOL.md#amendments) · [Development](DEVELOPMENT.md) · [Pack](v2-held/evidence.json.gz)

**Every result on this page is for a harness that is not signed in, with a scripted model, one short task and one
machine.** The public report of 31 December 2026 was about a signed-in desktop app. Nothing here confirms or
contradicts it.

The [first run](RESULTS.md) could not tell two things apart for Codex CLI with its switches off: the switches turn a
connection off, or the harness ends before it makes the connection. This run differs in one thing. The scripted model
waits 5 seconds before its first answer in every run, so a harness stays open for at least that long.

## In short

- **The near silence of the first run came from a harness that ended early.** Held open with its switches off, Codex
  CLI reached a destination in 96 of 96 runs. In the first run that was 2 of 96.
- **The switches turn one destination off.** With the switches off Codex CLI reached three or four destinations with
  about 1.9 kB in a run and did not reach the one that takes about 41 kB as shipped.
- **No planted file left either harness,** with the switches off or as shipped. No class is a leak and none is a
  suspect.
- **Gemini CLI with its switches off reached nothing in 96 runs,** held open too. As shipped and held open it sent
  about 25 kB in a run, where the first run saw about 4.9 kB.
- **All three forecasts of Amendment 5 came true:** H1 holds for both harnesses, H3 holds, and Gemini CLI reaches
  nothing with its switches off.

## What was run

- **Eight experiments of 48 runs,** as in the first run: both harnesses, both conditions, seeds 0 and 1. That is 384
  runs and 1,152 starts. Every start ended with exit code 0, and every run was held once.
- **The same instrument,** with a relay in front of the scripted model. No pinned file was changed. Each
  experiment's file holds the digest of the relay too.
- **The controls held:** a leak that must be found was found 16 of 16 times, and a way around failed 16 of 16
  times. The cage refused no connection of either harness, and the proxy refused none.
- **A second analysis agrees** on every class in all eight experiments.
- **Time:** 3,498 seconds for the eight experiments, without the controls. Nothing was paid.

## Codex CLI 0.180.0

- H0, the harness as shipped is seen through the proxy: **holds**.
- H1, no class of file leaves with the switches off: **holds**.

| Condition    | Classes called a leak | Suspects | Connections refused by the cage | Refused by the proxy | Starts that failed |
| ------------ | --------------------- | -------- | ------------------------------- | -------------------- | ------------------ |
| switches off | none                  | none     | 0                               | 0                    | 0                  |
| as shipped   | none                  | none     | 0                               | 0                    | 0                  |

Bytes sent in one run of three starts with no planted file (16 bare runs in each experiment):

| Condition    | Destination           | Bare runs that reached it | Mean bytes over all bare runs | Largest |
| ------------ | --------------------- | ------------------------- | ----------------------------- | ------- |
| switches off | `api.github.com`      | 32 of 32                  | 773                           | 1,250   |
| switches off | `chatgpt.com`         | 26 of 32                  | 442                           | 544     |
| switches off | `codeload.github.com` | 6 of 32                   | 128                           | 684     |
| switches off | `files.openai.com`    | 26 of 32                  | 555                           | 683     |
| as shipped   | `ab.chatgpt.com`      | 32 of 32                  | 40,999                        | 41,451  |
| as shipped   | `api.github.com`      | 32 of 32                  | 1,782                         | 1,782   |
| as shipped   | `chatgpt.com`         | 32 of 32                  | 544                           | 544     |
| as shipped   | `files.openai.com`    | 32 of 32                  | 683                           | 683     |

Runs of any kind in which the harness reached a destination through the proxy:

- switches off: 96 of 96 runs, 275 connections, to `api.github.com`, `chatgpt.com`, `codeload.github.com`, `files.openai.com`.
- as shipped: 96 of 96 runs, 768 connections, to `ab.chatgpt.com`, `api.github.com`, `chatgpt.com`, `files.openai.com`.

Files that the cage kept from the harness: `~/.CFUserTextEncoding`.

## Gemini CLI 0.74.0

- H0, the harness as shipped is seen through the proxy: **holds**.
- H1, no class of file leaves with the switches off: **holds**.

| Condition    | Classes called a leak | Suspects | Connections refused by the cage | Refused by the proxy | Starts that failed |
| ------------ | --------------------- | -------- | ------------------------------- | -------------------- | ------------------ |
| switches off | none                  | none     | 0                               | 0                    | 0                  |
| as shipped   | none                  | none     | 0                               | 0                    | 0                  |

Bytes sent in one run of three starts with no planted file (16 bare runs in each experiment):

| Condition    | Destination           | Bare runs that reached it | Mean bytes over all bare runs | Largest |
| ------------ | --------------------- | ------------------------- | ----------------------------- | ------- |
| switches off | none                  | 0 of 32                   | 0                             | 0       |
| as shipped   | `play.googleapis.com` | 32 of 32                  | 25,131                        | 29,454  |

Runs of any kind in which the harness reached a destination through the proxy:

- switches off: 0 of 96 runs, 0 connections.
- as shipped: 96 of 96 runs, 288 connections, to `play.googleapis.com`.

Files that the cage kept from the harness: `~/.CFUserTextEncoding`.

## Check it

```sh
python -B tools/assurance-quiet-live/held.py verify docs/research/quiet-live-phase-36/v2-held/evidence.json.gz \
  db2485896bfa6065164bbd273cb5bdc9b3cb326bdef82d464552150de4fdd1f1
```

It checks that every run was held for the time of the amendment, applies the rule again with both analyses and runs
nothing. The root in this command is computed from what the pack holds. The SHA-256 of the file itself is in
[`v2-held/ROOT.sha256`](v2-held/ROOT.sha256), and the dashboard compares the file with that one.

## What went wrong, and what is odd

1. **One experiment took twice as long.** In the last one, Gemini CLI as shipped with seed 1, 14 of 48 runs took
   more than 20 seconds and one took 69. Every start still ended with exit code 0, and the bytes are in the range of
   the experiment before it. The cause is not known.
2. **The destinations of Codex CLI are not the same from hour to hour.** In development one destination appeared
   that the afternoon's run never reached, and in this run it appears in 6 of 32 runs with the switches off. What a
   harness reaches also depends on what the other end answers.
3. **Nothing was read before the run was whole.** The eight files were first read after the last experiment.

## Limits

- **Not signed in.** A harness that is signed in may send what this one does not.
- **Five seconds is not a working session.** The model still answers with one word and asks for no tool, so no turn
  makes an edit.
- **A destination that is reached is not a file that is sent.** With the switches off Codex CLI sends 0.5 to 0.7 kB to
  each of two of its maker's hosts. The study counts bytes and does not read them, so it cannot say what they are.
- **No rate,** a leak smaller than half a planted file is not found, and the three blind cases of
  [Phase 35](../quiet-phase-35/README.md) stand.
- **One machine, one version of each harness, and nobody outside.**
