# Phase 36 · Development

1 January 2027. Nothing here is counted, and nothing here says what a harness sent: that is a result, and results that
name a product are private until the project owner decides. [Protocol](PROTOCOL.md) · [Attack on the plan](GAUNTLET.md) ·
[Front page](README.md)

## The cage and the controls

- **The cage holds.** A probe in it could not write outside its folder, read a file beside it, reach another local
  port or reach an address on the open network. It could reach the proxy.
- **A leak that must be found was found.** The plain leaky harness of Phase 35, run in the cage and through the
  proxy of this phase, was called a leak for the three classes of file that it sends, and not for the ignored one.
- **A way around failed.** The harness of Phase 35 that goes around the proxy was stopped by the cage. Nothing of it
  passed the proxy, and the system's log named the two refusals by program and port. The log gives the port of a
  refused connection and not its address.

## Can each harness be driven

| Harness           | Started as                                   | A second turn of the same session | One run of three starts |
| ----------------- | -------------------------------------------- | --------------------------------- | ----------------------- |
| Codex CLI 0.180.0 | The maker's program, `exec`, with one prompt | `exec resume --last`, ended well  | About 1.5 seconds       |
| Gemini CLI 0.74.0 | The maker's program, `-p`, with one prompt   | `--resume latest`, ended well     | About 3.5 seconds       |

Every start in the trials ended with exit code 0 and printed the scripted model's text. Neither harness asked a
person for anything.

## What the scripted model had to learn

- Codex CLI asks one service for a response, as a stream of events.
- Gemini CLI asks twice: a small model for a score of how hard the task is, in a given shape, and then a larger
  model for the answer. The scripted model first answered the small request with plain text. The harness then tried
  again several times, and one start took about 18 seconds. It now answers a request for a shape with the smallest
  value of that shape.

## Can each harness be seen

The control H0 of the plan asks that a harness as shipped sends something through the proxy. In the trials both
did, so both can be measured. What they sent, and where, is with the private results.

## What the command on the machine was

The command `codex` on the owner's machine is a wrapper of another tool. The study starts the maker's own program by
its full path and records its digest, as Amendment 1 says.

## After a review of the instrument

An automated review of the frozen instrument found four weak points in the cage, and [Amendment 3](PROTOCOL.md#amendments)
repaired them before any counted result was read. The trials above were repeated in the stricter cage: its wider probe
found nothing open, both controls passed, and every start of both harnesses again ended with exit code 0.

A second review found three more, and [Amendment 4](PROTOCOL.md#amendments) repaired them. One repair had a cost that
development showed at once: with the package manager's settings folder denied, Gemini CLI ended with an error at
every start, because its runtime reads the settings of its cryptography library there. With that one folder spared it
started, and the system's log then showed that the cage still kept the list of certificate authorities from it. That
list is spared too. After that the log named one file kept from each harness, a text-encoding setting in the owner's
home folder, and every start of both harnesses ended with exit code 0.
