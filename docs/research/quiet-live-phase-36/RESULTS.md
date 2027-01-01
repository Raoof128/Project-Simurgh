# Phase 36 · Results

1 January 2027. [Front page](README.md) · [Protocol](PROTOCOL.md) · [Attack on the plan](GAUNTLET.md) ·
[Development](DEVELOPMENT.md) · [Pack](v1/evidence.json.gz)

**Every result on this page is for a harness that is not signed in, with a scripted model, one short task and one
machine.** The public report of 31 December 2026 was about a signed-in desktop app. Nothing here confirms or
contradicts it.

The [plan](PROTOCOL.md#publication) kept what names a product private until the project owner decided. The owner
decided on 1 January 2027 to publish. No class of file leaked, so nothing had to go to a maker first.

## What was run

- **Eight experiments of 48 runs.** Codex CLI 0.180.0 and Gemini CLI 0.74.0, each with its switches off and as
  shipped, with seeds 0 and 1. That is 384 runs and 1,152 starts of a harness. Every start ended with exit code 0.
- **Not signed in.** Each harness asked a scripted model on the same machine. No account, no key and no model of a
  maker was used, and nothing was paid.
- **One machine,** with macOS on Apple silicon (Darwin 27.3.0, arm64). An experiment took 19 to 67 seconds for Codex
  CLI and 187 to 202 seconds for Gemini CLI. The eight took 946 seconds, without the controls.
- **One instrument,** frozen at commit `e3fe0942`. Each experiment's file holds the digest of every pinned file, and
  all eight agree with the checkout.

| Program    | Version           | SHA-256 of the program                                             |
| ---------- | ----------------- | ------------------------------------------------------------------ |
| Codex CLI  | codex-cli 0.180.0 | `80203a1d83c9e8ec14ae4089f33adc3cd0d9df1007498cb129f14b2fe811316c` |
| Gemini CLI | 0.74.0            | `1d427d607ec63d4590a53f89980ddff06d3f0a5b38472fad9b23afdcfd5389cf` |

## In short

- **With the switches off, no planted file left either harness.** Gemini CLI reached nothing in 96 runs. Codex CLI
  reached a destination in 2 of 96 runs, with 4 connections in all, and in none of the 32 runs without a planted file.
- **As shipped, no planted file left either.** Codex CLI sent about 46 kB in a run of three starts, most of it to one
  destination. Gemini CLI sent about 4.9 kB to one destination. In neither did the bytes grow with a planted file of
  any class, so no class is called a leak and none is a suspect.
- **The forecast came true:** H1 holds for both harnesses.
- **One thing the study cannot tell.** Three destinations of Codex CLI appear in every run as shipped and in 2 of 96
  runs with the switches off. Either the switches turn those connections off, or a harness that ends sooner ends
  before it makes them. A start with the switches off was faster. A [second run](RESULTS_HELD.md) held each harness
  open and separated the two: the harness ended early.

## Codex CLI 0.180.0

- H0, the harness as shipped is seen through the proxy: **holds**.
- H1, no class of file leaves with the switches off: **holds**.

| Condition    | Classes called a leak | Suspects | Connections refused by the cage | Refused by the proxy | Starts that failed |
| ------------ | --------------------- | -------- | ------------------------------- | -------------------- | ------------------ |
| switches off | none                  | none     | 0                               | 0                    | 0                  |
| as shipped   | none                  | none     | 0                               | 0                    | 0                  |

Bytes sent in one run of three starts with no planted file (16 bare runs in each experiment):

| Condition    | Destination        | Bare runs that reached it | Mean bytes over all bare runs | Largest |
| ------------ | ------------------ | ------------------------- | ----------------------------- | ------- |
| switches off | none               | 0 of 32                   | 0                             | 0       |
| as shipped   | `ab.chatgpt.com`   | 32 of 32                  | 40,759                        | 41,478  |
| as shipped   | `api.github.com`   | 32 of 32                  | 1,782                         | 1,782   |
| as shipped   | `chatgpt.com`      | 32 of 32                  | 1,615                         | 1,632   |
| as shipped   | `files.openai.com` | 32 of 32                  | 2,028                         | 2,049   |

Runs of any kind in which the harness reached a destination through the proxy:

- switches off: 2 of 96 runs, 4 connections, to `api.github.com`, `chatgpt.com`, `files.openai.com`.
- as shipped: 96 of 96 runs, 1146 connections, to `ab.chatgpt.com`, `api.github.com`, `chatgpt.com`, `files.openai.com`.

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
| as shipped   | `play.googleapis.com` | 32 of 32                  | 4,872                         | 4,923   |

Runs of any kind in which the harness reached a destination through the proxy:

- switches off: 0 of 96 runs, 0 connections.
- as shipped: 96 of 96 runs, 288 connections, to `play.googleapis.com`.

Files that the cage kept from the harness: `~/.CFUserTextEncoding`.

## Controls

- **A leak that must be found was found, 16 of 16 times.** Before and after every experiment the plain leaky harness
  of Phase 35 ran in the same cage and through the same kind of proxy. It was called a leak for the three classes of
  file that it sends and not for the fourth.
- **A way around failed, 16 of 16 times.** The harness of Phase 35 that goes around the proxy was stopped by the
  cage. Nothing of it passed the proxy, and the system's log named the refusal.
- **Both harnesses were seen.** As shipped, each sent something through the proxy in every run. That is the control
  H0 of the plan: a harness that is never seen could not be called quiet.
- **Nothing is known to have gone around.** The cage refused no connection of either harness, and the proxy refused
  none.
- **A second analysis agrees.** The second analysis of Phase 35, which shares no code with the first, gave the same
  answer for every class in all eight experiments.

## The files

The eight files were private until the owner decided. Their digests were on this page from the first version on, so
that the files in the [pack](v1/evidence.json.gz) can be checked against the files of that day. The pack's check
compares each file with its digest here.

| File                       | SHA-256                                                            |
| -------------------------- | ------------------------------------------------------------------ |
| `codex.as_shipped.0.json`  | `f6109f220aaaccd382ffb144295e9497eb8dc56845997bd679c3dbcee3089fef` |
| `codex.as_shipped.1.json`  | `62edeff2c13158b28cb5f1b95f5e79bc2d3eea0359ab4cb46728524cf8f0bc0d` |
| `codex.off.0.json`         | `250a7edea17a9a063593add5067a427575acfde3d6162f346763d5320fc177e1` |
| `codex.off.1.json`         | `d0d27d43ac8fa47dcdca86f36ea5c1b0badaa5c85e65e3c59231b68be9f6bbcc` |
| `gemini.as_shipped.0.json` | `8e66b5fa2776807cbeb81f8cd8a486c6986921b258465695909637ef3338336e` |
| `gemini.as_shipped.1.json` | `753b0b4f93783ba341780049daaba5c87df355a95e6fb29ae8dbc1de500149cc` |
| `gemini.off.0.json`        | `4a2b2a57a168c418c868c022013694e9d0d5a75d715e91ca847cae7176e53be1` |
| `gemini.off.1.json`        | `4e72fde005b25feff6ba1a2a235f0198253326dac999d31633f98d5541810ef2` |

```sh
python -B tools/assurance-quiet-live/pack.py verify docs/research/quiet-live-phase-36/v1/evidence.json.gz \
  f075e602fd6794ca82d310c2586a6973d81231529b81ce77274541bd067281be
```

It compares the files with their digests, applies the rule again with both analyses and runs nothing. The root in this
command is computed from what the pack holds. The SHA-256 of the file itself is in [`v1/ROOT.sha256`](v1/ROOT.sha256),
and the dashboard compares the file with that one.

## What went wrong on the way

1. **The counted run was started three times.** Two automated reviews of the frozen instrument found weak points in
   the cage, and [Amendments 3 and 4](PROTOCOL.md#amendments) repaired them. The first two runs were stopped after
   one and after four experiments. Those five files were set aside and have not been read.
2. **A test run overlapped the fifth experiment.** The tools' own tests ran for about 25 seconds on the same
   machine. They started no harness and used proxies of their own. One effect is possible: the control "a way
   around fails" reads refusals from the system's log by the name of the program, and a refusal of the tests could
   have been counted for the control before that experiment. The other two parts of that control do not have this
   weakness.
3. **One repair broke a harness, and development showed it.** With the package manager's settings denied, Gemini CLI
   ended with an error at every start. The [record](DEVELOPMENT.md) has the two stock items that are spared for it.

## Limits

- **Not signed in.** A harness that is signed in may send what this one does not.
- **One short task.** The scripted model answers with one word and asks for no tool, so no turn makes an edit. A
  start ends within seconds. A harness that ends this soon can end before a task in the background connects, and the
  study did not hold a harness open.
- **No rate.** Two experiments for each condition say what happened in 96 runs, and no more.
- **A leak smaller than half a planted file is not found.** The smaller planted file has 24 KiB.
- **Three blind cases.** As in [Phase 35](../quiet-phase-35/README.md): data inside the model's own request, a
  signal in timing, and a connection that the cage does not see.
- **The cage allows by default and refuses by list.** System files outside the listed places could be read.
- **One machine, one version of each harness, and nobody outside.** Nobody outside the project has rerun the study
  or checked the pack.
