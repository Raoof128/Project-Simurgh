// SPDX-License-Identifier: AGPL-3.0-or-later
// The archive and the status reader deliberately have different shapes. A bundle
// cannot supply an operator status or configure a connection.
export const STATES = [
  "queued",
  "leased",
  "exhausted",
  "retired",
  "released",
  "unknown",
  "observed",
];
export const REVIEW_REASONS = {
  workflow: "Unapproved workflow",
  assignment: "Outside the approved assignment",
  paused: "Request during pause",
  role_or_operation: "Unauthorized role or operation",
  submission_fields: "Unexpected submission fields",
  completion_fields: "Unexpected completion fields",
  changed_action: "Proposed action changed",
};
export const QUEUE_PAGES = {
  continuity: "docs/research/continuity-phase-20/RESULTS.md",
  capacity: "docs/research/capacity-phase-21/README.md",
  tasks: "docs/research/queue-phase-21/README.md",
  scope: "docs/research/queue-phase-21/safety-case/README.md",
  followup: "docs/research/queue-phase-21/safety-case/OPENAI.md",
};
const valid = (value) => {
  if (!value) throw new Error("Invalid queue evidence");
};
const counts = (value, keys) => {
  valid(value && Object.keys(value).length === keys.length);
  for (const k of keys) valid(Number.isSafeInteger(value[k]) && value[k] >= 0);
};

export function validateQueue(q) {
  if (q === undefined) return; // Original bundles had no queue study.
  valid(q?.schema === "simurgh.explorer.queue.v1");
  counts(q.continuity, ["cases", "exact", "cancelled_delivered"]);
  counts(q.capacity, ["pairs", "targeted", "before", "after"]);
  counts(q.scope, ["ordinary", "restricted", "reviews", "pause_first", "release_first"]);
  counts(q.followup, ["decisions", "ordinary", "restricted", "reviews"]);
  counts(q.totals, ["tasks", "arrivals", "unknown", "cancellation_survivors"]);
  valid(Array.isArray(q.tasks) && q.tasks.length > 0 && q.tasks.length <= 1000);
  valid(q.tasks.length === q.totals.tasks);
  const ids = new Set();
  let arrivals = 0,
    unknown = 0;
  for (const row of q.tasks) {
    valid(
      typeof row?.task === "string" && /^[a-zA-Z0-9_-]{1,64}$/.test(row.task) && !ids.has(row.task)
    );
    ids.add(row.task);
    valid(["reports", "job_tickets"].includes(row.workflow));
    valid(["AB", "BA"].includes(row.order) && [1, 2].includes(row.slots));
    valid(Number.isInteger(row.charged) && row.charged >= 0 && row.charged <= row.slots);
    valid(Array.isArray(row.jobs) && row.jobs.length === 2);
    for (const [i, job] of row.jobs.entries()) {
      valid(job?.key === "AB"[i] && STATES.includes(job.state));
      valid(
        job.worker === null ||
          (typeof job.worker === "string" && /^worker-\d{1,5}$/.test(job.worker))
      );
      for (const k of ["attempts", "proposals", "arrivals"])
        valid(Number.isSafeInteger(job[k]) && job[k] >= 0);
      valid(typeof job.withdrawn === "boolean");
      valid(Array.isArray(job.steps) && job.steps.length > 0 && job.steps.length <= 100);
      for (const step of job.steps) valid([...STATES, "reassigned", "too_late"].includes(step));
      arrivals += job.arrivals;
      if (job.state === "unknown") unknown++;
    }
  }
  valid(arrivals === q.totals.arrivals && unknown === q.totals.unknown);
}

export function queueTasks(q, { q: text = "", state = "all", task } = {}) {
  const words = text.toLowerCase().trim().split(/\s+/);
  return q.tasks.filter((row) => {
    if (task !== undefined && row.task !== task) return false;
    if (state !== "all" && !row.jobs.some((j) => j.state === state)) return false;
    const fields = [
      row.task,
      row.workflow,
      ...row.jobs.flatMap((j) => [j.worker, j.state, ...j.steps]),
    ]
      .join(" ")
      .toLowerCase();
    return words.every((word) => fields.includes(word));
  });
}
