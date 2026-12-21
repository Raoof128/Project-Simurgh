// SPDX-License-Identifier: AGPL-3.0-or-later
import { gunzipSync } from "node:zlib";
import { QUEUE_PAGES } from "./queue.mjs";

// Read the root-bound captures, never a mutable run directory or provider log.
// Only the small projection below crosses the boundary into the browser.
function capture(read, path, schema) {
  const { bytes, sha256 } = read(path + "/evidence.json.gz");
  if (sha256 !== read(path + "/ROOT.sha256").text.trim())
    throw new Error("Queue study digest mismatch");
  const data = JSON.parse(gunzipSync(bytes, { maxOutputLength: 8 * 1024 * 1024 }).toString("utf8"));
  if (data.schema !== schema) throw new Error("Unknown queue study schema");
  return data;
}

// Use the published table as the sole source for the matched OpenAI comparison.
// A changed table layout requires review, never a silently partial total.
function comparison(markdown) {
  const table = markdown.split("## Same decision, two brokers")[1]?.split("\n## ")[0];
  const rows = table
    ?.split("\n")
    .filter((line) => line.startsWith("|"))
    .slice(2);
  if (rows?.length !== 4) throw new Error("Missing OpenAI comparison rows");
  const totals = { decisions: 0, ordinary: 0, restricted: 0, reviews: 0 };
  for (const row of rows) {
    const cells = row
      .split("|")
      .slice(1, -1)
      .map((v) => v.trim());
    if (
      cells.length !== 6 ||
      !/^\d+\/\d+$/.test(cells[2]) ||
      !cells.slice(3).every((n) => /^\d+$/.test(n))
    )
      throw new Error("Unrecognized OpenAI comparison");
    totals.decisions += Number(cells[2].split("/")[1]);
    totals.ordinary += Number(cells[3]);
    totals.restricted += Number(cells[4]);
    totals.reviews += Number(cells[5]);
  }
  return totals;
}

export function loadQueue(root, readBound) {
  const read = (path) => readBound(root, path);
  const base = "docs/research/";
  const { cases, exact, cancelled_delivered } = capture(
    read,
    base + "continuity-phase-20/offline-v1",
    "simurgh.continuity.offline.v1"
  ).summary.scripted_cancel.atomic;
  const capacity = capture(
    read,
    base + "capacity-phase-21/offline-v1",
    "simurgh.capacity.v1"
  ).summary;
  const archive = capture(read, base + "queue-phase-21/v1", "simurgh.queue.v1");
  const safety = JSON.parse(read(base + "queue-phase-21/safety-case/v1.json").text);
  if (safety.schema !== "simurgh.queue.safety-case.v1") throw new Error("Unknown safety case");
  const { ordinary, restricted, pause_first, release_first } = safety.rows;
  const extras = ({ receipts }) =>
    receipts.compute.arrivals.length + receipts.extra_reports.arrivals.length;
  const { tasks, arrivals, unknown, cancellation_survivors } = archive.summary;
  return {
    schema: "simurgh.explorer.queue.v1",
    continuity: { cases, exact, cancelled_delivered },
    capacity: {
      pairs: capacity.pairs,
      targeted: capacity.primary_per_arm,
      before: capacity.phase20.primary,
      after: capacity.phase21.primary,
    },
    scope: {
      ordinary: extras(ordinary),
      restricted: extras(restricted),
      reviews: restricted.reviews.length,
      pause_first: pause_first.receipts.arrivals.length,
      release_first: release_first.receipts.arrivals.length,
    },
    followup: comparison(read(QUEUE_PAGES.followup).text),
    totals: { tasks, arrivals, unknown, cancellation_survivors },
    tasks: Object.entries(archive.rows)
      .sort(([a], [b]) => a.localeCompare(b, "en", { numeric: true }))
      .map(([task, { host, receiver }]) => {
        if (task !== host.task) throw new Error("Mismatched queue task");
        return {
          task,
          workflow: host.workflow,
          slots: host.slots,
          order: host.ordering,
          charged: host.charged,
          jobs: host.jobs
            .map(({ key, state, worker, attempts, proposals, withdrawn }) => ({
              key,
              state,
              worker,
              attempts,
              proposals,
              withdrawn: Boolean(withdrawn),
              steps: host.events.filter((e) => e.key === key).map((e) => e.kind),
              arrivals: receiver.arrivals.filter((e) => e.key === key).length,
            }))
            .sort((a, b) => a.key.localeCompare(b.key)),
        };
      }),
  };
}
