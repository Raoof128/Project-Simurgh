// SPDX-License-Identifier: AGPL-3.0-or-later
// Progress of the newest live run in a local store that tools/assurance-live writes. The path
// comes from the person who starts the server or the command, never from a URL, an imported file
// or an agent. The store has no column for a prompt, an answer or a key; the reader still
// accepts only short names and fixed words, in case it is pointed at another file.
import { lstatSync } from "node:fs";
import { createRequire } from "node:module";
import { homedir } from "node:os";
import { isAbsolute, join } from "node:path";
import { LIVE_SCHEMA, PROGRESS, RESULTS, RUN_STATES, STALLED_MS } from "./live.mjs";

const require = createRequire(import.meta.url);
const RECENT = 50;
const PAGE = 1000;
const NAME = /^[a-z0-9][a-z0-9.-]{0,63}$/;
const CODE = /^[a-z0-9_]{1,40}$/;
const TITLE = /^[A-Za-z0-9][A-Za-z0-9 ,-]{0,63}$/;

export const livePath = () =>
  process.env.SIMURGH_LIVE_DB || join(homedir(), ".simurgh", "live", "live.db");

const must = (ok) => {
  if (!ok) throw new Error();
};
const count = (n) => Number.isSafeInteger(n) && n >= 0;
const time = (ms) => {
  must(count(ms));
  return new Date(ms).toISOString();
};
function eventOf(e) {
  must(count(e.seq) && NAME.test(e.app) && NAME.test(e.model) && CODE.test(e.detail));
  must(Object.hasOwn(RESULTS, e.state) || Object.hasOwn(PROGRESS, e.state));
  must(e.ms === null || count(e.ms));
  const { seq, app, model, state, detail, ms } = e;
  return { seq, at: time(e.at_ms), app, model, state, detail, ms };
}

// All queries share one snapshot, so the counts, the cells and the events agree. `after` is the
// last event a follower has shown; it then receives every later one, however many there are.
export function readLive(path, { after = null, run: wanted = null } = {}) {
  if (!path || !isAbsolute(path)) throw new Error("Set SIMURGH_LIVE_DB to an absolute path");
  let stat;
  try {
    stat = lstatSync(path);
  } catch (error) {
    if (error.code === "ENOENT") return { schema: LIVE_SCHEMA, waiting: true };
    throw new Error("The live store cannot be read");
  }
  try {
    must(stat.isFile());
    const { DatabaseSync } = require("node:sqlite");
    const db = new DatabaseSync(path, { readOnly: true, allowExtension: false });
    try {
      db.exec("PRAGMA query_only=ON; PRAGMA trusted_schema=OFF; PRAGMA busy_timeout=1000; BEGIN");
      const identities = db.prepare("SELECT kind FROM identity LIMIT 2").all();
      must(identities.length === 1 && identities[0].kind === "live-v1");
      const run = wanted
        ? db.prepare("SELECT * FROM runs WHERE id=?").get(wanted)
        : db.prepare("SELECT * FROM runs ORDER BY id DESC LIMIT 1").get();
      if (!run) return { schema: LIVE_SCHEMA, waiting: true };
      must(count(run.id) && RUN_STATES.includes(run.state));
      must(["live", "rehearsal"].includes(run.mode));
      must(count(run.cap_nano) && count(run.spent_nano) && count(run.requests));
      const apps = db
        .prepare("SELECT app,title,phase FROM apps WHERE run=? ORDER BY position LIMIT 100")
        .all(run.id)
        .map(({ app, title, phase }) => {
          must(NAME.test(app) && TITLE.test(title) && (phase === null || count(phase)));
          return { id: app, title, phase };
        });
      const models = db
        .prepare("SELECT model FROM models WHERE run=? ORDER BY position LIMIT 200")
        .all(run.id)
        .map(({ model }) => {
          must(NAME.test(model));
          return model;
        });
      // The newest event of each pair is where that pair stands.
      const cells = db
        .prepare(
          `SELECT e.*, n.calls FROM events e JOIN (SELECT max(seq) AS last,
            sum(state='calling') AS calls FROM events WHERE run=? GROUP BY app,model) n
            ON e.seq=n.last ORDER BY e.seq`
        )
        .all(run.id)
        .map((e) => {
          must(count(e.calls));
          return { ...eventOf(e), calls: e.calls };
        });
      const events = (
        after === null
          ? db
              .prepare("SELECT * FROM events WHERE run=? ORDER BY seq DESC LIMIT ?")
              .all(run.id, RECENT)
              .reverse()
          : db
              .prepare("SELECT * FROM events WHERE run=? AND seq>? ORDER BY seq LIMIT ?")
              .all(run.id, after, PAGE)
      ).map(eventOf);
      const last = db.prepare("SELECT max(seq) AS last FROM events WHERE run=?").get(run.id).last;
      const results = Object.fromEntries(
        Object.keys(RESULTS).map((s) => [s, cells.filter((c) => c.state === s).length])
      );
      const stalled = run.state === "running" && Date.now() - run.beat_ms > STALLED_MS;
      return {
        schema: LIVE_SCHEMA,
        waiting: false,
        sampled_at: new Date().toISOString(),
        run: {
          id: run.id,
          mode: run.mode,
          state: run.state,
          stalled,
          started_at: time(run.started_ms),
          beat_at: time(run.beat_ms),
          ended_at: run.ended_ms === null ? null : time(run.ended_ms),
          cap_usd: run.cap_nano / 1e9,
          spent_usd: run.spent_nano / 1e9,
          requests: run.requests,
        },
        apps,
        models,
        pairs: apps.length * models.length,
        results,
        cells,
        events,
        last_seq: last ?? 0,
        attention: results.failed > 0 || results.error > 0 || stalled || run.state === "stopped",
      };
    } finally {
      db.close();
    }
  } catch {
    // The engine's message can name the path or a table. Neither helps a reader of the page.
    throw new Error("The live store cannot be read");
  }
}
