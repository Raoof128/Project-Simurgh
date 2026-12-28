#!/usr/bin/env node
// SPDX-License-Identifier: AGPL-3.0-or-later
// The explorer from a command line. Every answer is JSON on standard output; a refusal is JSON
// on standard error. The commands themselves are in agent.mjs, shared with the tool server.
import { readFileSync } from "node:fs";
import { parseArgs } from "node:util";
import { COMMANDS, EXIT, NOTICE, OPTIONS, load, run, serve } from "./agent.mjs";
import { readApprovals } from "./approval-status.mjs";
import { livePath, readLive } from "./live-status.mjs";
import { readStatus } from "./queue-status.mjs";
import { queryRecords } from "./core.mjs";

const sleep = (ms) => new Promise((resolve) => setTimeout(resolve, ms));

// One JSON line for the run, one for each event in order, and one when the run ends. Started
// before a run, it waits. An event is never skipped: each read asks for what follows the last.
async function followLive(path) {
  const line = (kind, value) => console.log(JSON.stringify({ kind, ...value }));
  const about = ({ run, results, pairs }) => ({ run, results, pairs });
  let run = null,
    after = 0,
    warned = false,
    misses = 0;
  const first = readLive(path);
  const old = !first.waiting && first.run.state !== "running" ? first.run.id : null;
  if (first.waiting || old) line("waiting", { last_run: old });
  while (true) {
    let status;
    try {
      status = readLive(path, { after, run });
      misses = 0;
    } catch (error) {
      // One read can lose to a busy writer. Five seconds without a read is a fault.
      if (++misses === 10) throw error;
      await sleep(500);
      continue;
    }
    if (!status.waiting && status.run.id !== old) {
      if (run === null) {
        run = status.run.id;
        line("run", about(status));
      }
      for (const event of status.events) line("event", event);
      after = status.events.at(-1)?.seq ?? after;
      if (after === status.last_seq && status.run.state !== "running") {
        line("end", about(status));
        return status.attention;
      }
      if (status.run.stalled && !warned)
        process.stderr.write("\x07The run stopped reporting. Check the terminal it runs in.\n");
      warned = status.run.stalled;
    }
    await sleep(500);
  }
}

const version = JSON.parse(
  readFileSync(new URL("./package.json", import.meta.url), "utf8")
).version;
try {
  const { values: o, positionals: p } = parseArgs({
    allowPositionals: true,
    options: {
      ...OPTIONS,
      current: { type: "boolean" },
      approvals: { type: "boolean" },
      follow: { type: "boolean" },
      help: { type: "boolean" },
    },
  });
  if (o.help || !p.length) {
    console.log(
      [
        `Simurgh evidence explorer ${version}: a JSON interface that changes nothing in the repository`,
        "",
        ...COMMANDS.map((c) => `  ${c.name.padEnd(11)} ${c.summary}`),
        "  queue --current   Read broker counts from SIMURGH_QUEUE_DB. Add --follow for alerts.",
        "  live --approvals  Read the verified Phase 29 results from this checkout.",
        "  live --follow     Print each event of a live run as it happens, until the run ends.",
        "  export      The index with the outcome records a filter keeps, as a bundle",
        "  mcp         Serve the same commands as tools over standard input and output",
        "",
        "Arguments are given as --name value. Run the commands command for each one's arguments.",
        "Exit codes: 0 done; 2 refused; 3 done, and check, watch, live or queue --current found something to look at.",
        NOTICE,
      ].join("\n")
    );
  } else if (p.length !== 1) {
    throw new Error("Exactly one command is required");
  } else if (o.approvals) {
    if (p[0] !== "live" || Object.keys(o).length !== 1) throw new Error("Use live --approvals");
    const snapshot = readApprovals();
    if (!snapshot) throw new Error("No Phase 29 results available");
    console.log(JSON.stringify(snapshot, null, 2));
  } else if (p[0] === "live") {
    if (Object.keys(o).some((k) => k !== "follow")) throw new Error("Use live [--follow]");
    let attention;
    if (o.follow) attention = await followLive(livePath());
    else {
      const status = readLive(livePath());
      console.log(JSON.stringify(status, null, 2));
      attention = status.attention;
    }
    if (attention) process.exitCode = EXIT.attention;
  } else if (o.current || o.follow) {
    if (
      p[0] !== "queue" ||
      !o.current ||
      Object.keys(o).some((k) => !["current", "follow"].includes(k))
    )
      throw new Error("Use queue --current [--follow] without archive options");
    let previous;
    do {
      const status = readStatus(process.env.SIMURGH_QUEUE_DB);
      const signal = JSON.stringify([
        status.paused,
        status.reviews,
        status.states.unknown,
        status.states.exhausted,
      ]);
      if (o.follow && status.attention && signal !== previous)
        process.stderr.write(
          "\x07Queue needs review. Check paused, reasons, unknown and exhausted.\n"
        );
      previous = signal;
      console.log(JSON.stringify(status));
      if (!o.follow) {
        if (status.attention) process.exitCode = EXIT.attention;
        break;
      }
      await sleep(3000);
    } while (true);
  } else if (p[0] === "mcp") {
    await serve(process.stdin, process.stdout, version);
  } else if (p[0] === "export") {
    const { bundle: b } = load(o);
    const records = queryRecords(b, { q: o.q, kind: o.kind, control: o.control, model: o.model });
    if (!records.length) throw new Error("Cannot export an empty selection");
    console.log(
      JSON.stringify(
        { ...b, records, selection: { total: b.records.length, retained: records.length } },
        null,
        2
      )
    );
  } else {
    const out = await run(p[0], o);
    console.log(JSON.stringify(out, null, 2));
    if (out.attention) process.exitCode = EXIT.attention;
  }
} catch (e) {
  console.error(JSON.stringify({ error: e.message }));
  process.exitCode = EXIT.refused;
}
