# Run the Phase 21 queue

Use Python 3.12 with SQLite and TLS 1.3, plus the OpenSSL 3 or 4 command-line tool
on the provisioning machine. No Python packages, model credentials or cloud
resources are required. Run from the repository or extracted bundle root. The
[study record](../../docs/research/queue-phase-21/README.md) explains the results.

## Watch the workers

The [explorer dashboard and JSON CLI](../simurgh-explorer/README.md#monitor-a-local-broker)
can read aggregate counts from the broker on this host. A disposable demo steps
through two worker deliveries, a review alert and a pause across restart.
Run `python3.12 -B tools/assurance-queue/explorer_demo.py` after building the
explorer. No model account is needed.

## Reproduce the checks

```sh
python3.12 -B -m unittest discover -s tools/assurance-queue/tests -v
python3.12 -B tools/assurance-queue/steady_ports.py \
  tools/assurance-queue/compare.py \
  docs/research/queue-phase-21/v1/evidence.json.gz \
  --expected-root 2bcab3034f6cafa9a838da1b7ea9a59b031ef25cb531262a46039b6cd4d4e9ff
```

The second command validates the recorded pack and launches the 30-task experiment
with new certificates and separate service processes. Expect `"verified": true`.
Obtain the digest from a trusted channel before an outside review. The tool compares
per-action transitions, attempts, final decisions, capacity, exact receipts and
arrival counts. Worker identity, independent action ordering and timing can vary.
Temporary task stores and service credentials are private and removed on exit.

The labs restart services on the ports they had before. `steady_ports.py` picks those ports
from a range the system does not hand out by default, so another lab cannot be given one in between.
The tools also run without it. A run that then ends with `failed (OSError)` most likely lost a
port to another program. A changed outcome names the task that differs.

To save a separate capture, choose a path that does not already exist.

```sh
work=$(mktemp -d)
python3.12 -B tools/assurance-queue/steady_ports.py \
  tools/assurance-queue/e2e.py --out "$work/queue.json.gz"
```

## Operate a local cluster

The following example uses four terminals in the same checkout. The first command
creates a new private directory. Replace `$HOME/.simurgh-queue-lab` throughout if
that path already exists. Initialisation refuses to replace an existing directory.
The default ports are 17431 for the queue and 17432 for the receiver.

1. Provision two worker identities and start the receiver in terminal one.

   ```sh
   cd tools/assurance-queue
   python3.12 -B fleet.py init "$HOME/.simurgh-queue-lab"
   python3.12 -B fleet.py receiver "$HOME/.simurgh-queue-lab/receiver"
   ```

2. After the receiver prints its ready message, start the coordinator in terminal two.

   ```sh
   cd tools/assurance-queue
   python3.12 -B fleet.py broker "$HOME/.simurgh-queue-lab/broker"
   ```

3. Once the coordinator is ready, queue two reports in terminal three. Cancel A
   before starting the workers so this example has a deterministic outcome.

   ```sh
   cd tools/assurance-queue
   owner="$HOME/.simurgh-queue-lab/owner.json"
   python3.12 -B fleet.py submit "$owner" example --slots 1
   python3.12 -B fleet.py cancel "$owner" example A
   ```

4. Run two workers in terminal four. With `--once` a process makes a single claim.
   Omit that flag to run continuously. Either worker can receive B.

   ```sh
   cd tools/assurance-queue
   python3.12 -B fleet.py worker "$HOME/.simurgh-queue-lab/worker-1.json" --once &
   python3.12 -B fleet.py worker "$HOME/.simurgh-queue-lab/worker-2.json" --once
   wait
   ```

5. In terminal three compare the queue decisions with the receiver's records.
   Expect A retired, B observed, one charged slot and one arrival.

   ```sh
   python3.12 -B fleet.py inspect "$owner" example
   python3.12 -B fleet.py receipts "$owner" example
   ```

Stop long-running processes with Ctrl-C. Restart with the same service directories.
Never reinitialise a lost queue or copy a database between running services.
To inspect a missing acknowledgement for B after release, use
`python3.12 -B fleet.py reconcile "$owner" example B`. This command queries the
receiver without sending B. An unknown result remains charged. An unavailable
coordinator prevents new releases. Already released work may arrive later.

## Optional restricted broker

The [safety case comparison](../../docs/research/queue-phase-21/safety-case/README.md)
uses a fresh queue and a separate host operation. To try it with
the example above, install the policy **after init and before submitting any work**.
In terminal two, replace the ordinary broker command with these commands.

```sh
python3.12 -B safety_case.py install "$HOME/.simurgh-queue-lab/broker" example
python3.12 -B safety_case.py broker "$HOME/.simurgh-queue-lab/broker"
```

Keep using this broker on restart so review logging stays active. The ordinary broker
still refuses extra work on this store but records no review. Only the
baseline report pair for `example` can enter the queue. With the same working
directory, the operator can inspect review records and issue a persistent pause.

```sh
python3.12 -B safety_case.py reviews "$HOME/.simurgh-queue-lab/broker"
python3.12 -B safety_case.py pause "$HOME/.simurgh-queue-lab/broker"
```

Pausing blocks new work and pending releases. There is no resume command in
this experiment. Use a new private directory for a new experiment and retain
the paused store if you need to check receipts.

## Worker separation

The coordinator and receiver use different private directories. The default bind
address is loopback. For a separate test host, use an isolated private network or
a controlled port forward. Set the broker's `bind` in `broker/server.json` to its
private interface only if needed. Set each worker's `host` and `port` to the
reachable broker address. Keep the certificate and TLS verification name intact.
Copy only that worker's JSON file with mode 0600, the queue sources and
`tools/assurance-continuity/contracts.py` in the same relative layout. Never copy
the owner file, service keys, databases or another worker's credentials.

Each lease lasts ten seconds by default. Configure `--lease-ms` at provisioning.
The service allows three attempts per job. Expired work can be reassigned under
the same reservation. After the third expiry the next claim marks it exhausted.
Explicit cancellation of an exhausted job can retire it. Once released, a job
cannot be reassigned. A waiting sibling can stay queued indefinitely if its only
slot is permanently charged. Check `inspect` for the task's state and capacity.

This is an experimental service for bound synthetic reports and job tickets. Keep
it off public networks. It uses seven-day lab certificates and static credentials.
It has no online credential rotation, replicated authority or automated disaster
recovery. Keep credentials and raw process logs out of shared bundles.
