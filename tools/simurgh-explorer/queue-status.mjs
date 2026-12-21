// SPDX-License-Identifier: AGPL-3.0-or-later
import { lstatSync } from "node:fs";
import { createRequire } from "node:module";
import { isAbsolute } from "node:path";
import { STATES } from "./queue.mjs";

const REASONS = [
  "workflow",
  "assignment",
  "paused",
  "role_or_operation",
  "submission_fields",
  "completion_fields",
  "changed_action",
];
const require = createRequire(import.meta.url);

// Never accept a database path from a URL, imported bundle or agent. All
// queries share one snapshot. Neither task names nor free-form SQL values
// should reach the client, even if the wrong store is selected.
export function readStatus(path) {
  if (!path) throw new Error("Set SIMURGH_QUEUE_DB to the absolute path of the broker state.db");
  try {
    if (!isAbsolute(path) || !lstatSync(path).isFile()) throw new Error();
    // Load SQLite only for an operator explicitly monitoring a local store.
    const { DatabaseSync } = require("node:sqlite");
    const db = new DatabaseSync(path, { readOnly: true, allowExtension: false });
    try {
      db.exec("PRAGMA query_only=ON; PRAGMA trusted_schema=OFF; PRAGMA busy_timeout=250; BEGIN");
      const identities = db.prepare("SELECT kind FROM identity LIMIT 2").all();
      if (identities.length !== 1 || identities[0].kind !== "queue-v1") throw new Error();
      const schema = db
        .prepare("SELECT name,type FROM sqlite_schema WHERE name GLOB 'case_*'")
        .all();
      const restricted = schema.length > 0;
      const states = Object.fromEntries(STATES.map((k) => [k, 0]));
      for (const { state, n } of db
        .prepare("SELECT state, count(*) AS n FROM jobs GROUP BY state")
        .all()) {
        if (!STATES.includes(state)) throw new Error();
        states[state] = n;
      }
      const tasks = db.prepare("SELECT count(*) AS n FROM tasks").get().n;
      if (Object.values(states).reduce((a, b) => a + b, 0) !== 2 * tasks) throw new Error();
      let paused = false,
        reviews = 0;
      const reasons = {};
      if (restricted) {
        for (const [key, type] of [
          ["case_policy", "table"],
          ["case_reviews", "table"],
          ["case_admission", "trigger"],
          ["case_progress", "trigger"],
        ])
          if (!schema.some((s) => s.name === key && s.type === type)) throw new Error();
        const rows = db.prepare("SELECT paused FROM case_policy LIMIT 2").all();
        if (rows.length !== 1 || ![0, 1].includes(rows[0].paused)) throw new Error();
        paused = rows[0].paused === 1;
        for (const { reason, n } of db
          .prepare("SELECT reason,count(*) AS n FROM case_reviews GROUP BY reason")
          .all()) {
          if (!REASONS.includes(reason)) throw new Error();
          reasons[reason] = n;
          reviews += n;
        }
      }
      return {
        schema: "simurgh.queue.status.v1",
        sampled_at: new Date().toISOString(),
        tasks,
        states,
        restricted,
        paused,
        reviews,
        reasons,
        attention: Boolean(paused || reviews || states.unknown || states.exhausted),
      };
    } finally {
      db.close();
    }
  } catch {
    // Driver errors can include a private path, schema or database content.
    throw new Error("Broker status unavailable. Check the queue store and Node SQLite support.");
  }
}
