# Offline reproduction of Phases 20 and 21

Use a fresh directory on a machine you control. Review the source and verify the
expected archive and pack digests through a separate trusted channel. A checksum
shipped beside an archive can detect accidental changes only. The kit contains
the source needed for these checks and synthetic records. It has no live captures.

## Run

Use CPython 3.12 with SQLite and support for spawning processes. From the repository
or extracted kit root, choose a fresh output name and run offline.

```sh
python3.12 -I -B tools/assurance-capacity/operator_check.py > receipt.json
```

The runner uses the standard library. Each child has a five-minute timeout. It
runs two replay commands and two test suites in separate interpreters. The receipt
contains relative arguments, exit statuses, platform versions, counts and replay
summaries. The process exits zero only on success. Preserve stderr locally on failure.
Do not share absolute paths, raw logs, credentials or temporary task databases.

## Compare

- Phase 20 pack SHA-256 is `101f4907fd659d2203601e0c46fd7fe78e2ac2cc1a7b1042fa3f22bf07a1233b`.
  Check 155 tests and 144 versus 192 exact outcomes in the original 192 scripted
  cancellations. The provider responses in this offline check are fixtures.
- Phase 21 pack SHA-256 is `6d00b8d8cddd3d6bfe1b9059755b8b4a0de11d17e9975f769a6996577a1c05b8`.
  Check 28 tests and 112 pairs. Expect 0 versus 8 in the primary subset and 80
  versus 88 surviving deliveries across 96 withdrawals per policy.
- Both policies should have 16 irrevocable deliveries and zero releases of an
  action after its withdrawal. Check the [timing rules](PROTOCOL.md).

Record the kit digest, system and architecture, interpreter, SQLite version, four
exits, test counts and any first differing pair or failed test. Note any changes
to the environment or files. Preserve failures even if the next run passes.

A separate machine checks portability. A stronger follow-up uses new tasks and a
receiver controlled by the outside operator, hidden until the protocol is fixed.
Report that result separately. Never add an outside run to the published denominators.
