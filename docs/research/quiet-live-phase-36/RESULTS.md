# Phase 36 · Results that name no product's traffic

1 January 2027. [Front page](README.md) · [Protocol](PROTOCOL.md) · [Attack on the plan](GAUNTLET.md) ·
[Development](DEVELOPMENT.md)

**The counted run is done. What each harness sent, and the answer to the main claim, are private until the project
owner decides.** The [plan](PROTOCOL.md#publication) set that rule before any run. This page has what names no
product's traffic: what was run, the controls, and what went wrong on the way.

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

## Controls

- **A leak that must be found was found, 16 of 16 times.** Before and after every experiment the plain leaky harness
  of Phase 35 ran in the same cage and through the same kind of proxy. It was called a leak for the three classes of
  file that it sends and not for the fourth.
- **A way around failed, 16 of 16 times.** The harness of Phase 35 that goes around the proxy was stopped by the
  cage. Nothing of it passed the proxy, and the system's log named the refusal.
- **Both harnesses were seen.** As shipped, each sent something through the proxy in every experiment. That is the
  control H0 of the plan: a harness that is never seen could not be called quiet.
- **Nothing is known to have gone around.** The cage refused no connection of either harness, and the proxy refused
  none.
- **The cage kept one file from each harness:** a text-encoding setting in the owner's home folder.
- **A second analysis agrees.** The second analysis of Phase 35, which shares no code with the first, gave the same
  answer for every class in all eight experiments.

## What is private

The answer to H1 for each harness, the bytes sent to each destination, the destinations, whether the forecast came
true, and whether anything had to be reported to a maker. The eight files have these digests, so that a later
publication can be checked against the files of today.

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

- **Not signed in.** The public report of 31 December 2026 was about a signed-in desktop app. Nothing here confirms
  or contradicts it.
- **One short task.** The scripted model answers with one word and asks for no tool. A start ends within seconds. A
  harness that ends this soon can end before a task in the background connects, and the study did not hold a harness
  open.
- **No rate.** Two experiments for each condition say what happened in 96 runs, and no more.
- **Three blind cases.** As in [Phase 35](../quiet-phase-35/README.md): data inside the model's own request, a
  signal in timing, and a connection that the cage does not see.
- **The cage allows by default and refuses by list.** System files outside the listed places could be read.
- **One machine, one version of each harness, and nobody outside.** The raw files are private, so nobody outside the
  project can check the private results yet.
