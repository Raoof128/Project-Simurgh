// SPDX-License-Identifier: AGPL-3.0-or-later
import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import { mkdtempSync, readFileSync, rmSync, symlinkSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { DatabaseSync } from "node:sqlite";
import { test } from "node:test";
import { fileURLToPath } from "node:url";
import { answer, run, snapshot, compare } from "../agent.mjs";
import { parseBundle } from "../core.mjs";
import { buildIndex, readBound, ROOT } from "../index.mjs";
import { loadQueue } from "../queue-index.mjs";
import { QUEUE_PAGES, validateQueue } from "../queue.mjs";
import { readStatus } from "../queue-status.mjs";
import { createExplorerServer } from "../serve.mjs";

const cli = fileURLToPath(new URL("../cli.mjs", import.meta.url));
const bundle = buildIndex();
const archive = bundle.queue;
const tool = async (args) =>
  (
    await answer(
      {
        jsonrpc: "2.0",
        id: 1,
        method: "tools/call",
        params: { name: "simurgh_queue", arguments: args },
      },
      "test"
    )
  ).result;

test("the archive accounts for every receipt, includes source pages and discards private fields", () => {
  assert.deepEqual(archive.totals, {
    tasks: 30,
    arrivals: 43,
    cancellation_survivors: 8,
    unknown: 1,
  });
  assert.deepEqual(archive.capacity, { pairs: 112, targeted: 8, before: 0, after: 8 });
  assert.deepEqual(archive.continuity, { cases: 192, exact: 192, cancelled_delivered: 0 });
  assert.deepEqual(archive.followup, {
    decisions: 188,
    ordinary: 216,
    restricted: 0,
    reviews: 160,
  });
  assert.deepEqual(archive.scope, {
    ordinary: 4,
    restricted: 0,
    reviews: 5,
    pause_first: 0,
    release_first: 1,
  });
  for (const path of Object.values(QUEUE_PAGES))
    assert.ok(bundle.documents.some((d) => d.id === path));
  assert.doesNotMatch(
    JSON.stringify(archive),
    /"(lease|payload|body|destination|deadline|created|at_ms|cluster|approved)":/
  );
  assert.deepEqual(parseBundle(JSON.stringify(bundle)).queue, archive);
  const { queue, ...old } = bundle;
  assert.equal(parseBundle(JSON.stringify(old)).queue, undefined);
});

test("a changed capture, incomplete comparison, duplicate task or malformed imported job is refused", () => {
  assert.throws(
    () => loadQueue(ROOT, (root, path) => ({ ...readBound(root, path), sha256: "0".repeat(64) })),
    /digest/
  );
  assert.throws(
    () =>
      loadQueue(ROOT, (root, path) =>
        path === QUEUE_PAGES.followup ? { text: "" } : readBound(root, path)
      ),
    /comparison/
  );
  for (const change of [
    (q) => q.tasks.splice(0, 1),
    (q) => (q.tasks[0].task = q.tasks[1].task),
    (q) => (q.tasks[0].task = "bad;echo"),
    (q) => q.tasks[0].jobs[0].steps.push({}),
    (q) => (q.tasks[0].jobs[0].worker = "private"),
    (q) => (q.tasks[0].jobs[1].key = "A"),
    (q) => q.totals.arrivals++,
    (q) => (q.followup.reviews = -1),
  ]) {
    const q = structuredClone(archive);
    change(q);
    assert.throws(() => validateQueue(q), /Invalid queue/);
  }
});

test("JSON commands and stdio agree on exact tasks, state and worker filters", async () => {
  const rows = archive.tasks.filter((r) => r.jobs.some((j) => j.state === "unknown"));
  const task = rows[0].task;
  const result = spawnSync(process.execPath, [cli, "queue", "--task=" + task], {
    encoding: "utf8",
  });
  assert.equal(result.status, 0, result.stderr);
  assert.deepEqual(JSON.parse(result.stdout).data.tasks, rows);
  const mcp = await tool({ state: "unknown", q: rows[0].jobs[0].worker });
  assert.equal(mcp.isError, false);
  assert.deepEqual(JSON.parse(mcp.content[0].text).data, JSON.parse(result.stdout).data);
  assert.deepEqual((await run("queue", { q: "absent-task" })).data.tasks, []);
  await assert.rejects(run("queue", { task: "absent-task" }), /not found/);
  for (const options of [
    { current: true },
    { follow: true },
    { file: "/ignored" },
    { state: "invalid" },
  ])
    assert.equal((await tool(options)).isError, true);
  for (const flags of [
    ["--current", "--file", "data.json"],
    ["--follow"],
    ["--current", "--state", "unknown"],
  ]) {
    const r = spawnSync(process.execPath, [cli, "queue", ...flags], {
      encoding: "utf8",
      timeout: 5000,
    });
    assert.equal(r.status, 2);
    assert.equal(r.stdout, "");
  }
});

test("archive watcher notices a changed queue and accepts pre-queue baselines", async () => {
  const now = await snapshot(bundle, { imported: true });
  const old = { ...now };
  delete old.queue_sha256;
  assert.deepEqual(compare(old, now), []);
  const events = compare({ ...now, queue_sha256: "0".repeat(64) }, now);
  assert.deepEqual(
    events.map((e) => [e.kind, e.serious]),
    [["queue_changed", true]]
  );
});

test("status is opt-in, read only and aggregate, with no client-controlled path", async (t) => {
  const dir = mkdtempSync(join(tmpdir(), "simurgh-queue-test-"));
  t.after(() => rmSync(dir, { recursive: true, force: true }));
  const path = join(dir, "state.db");
  const db = new DatabaseSync(path);
  t.after(() => db.close());
  db.exec(`CREATE TABLE identity(kind TEXT,cluster TEXT);
    INSERT INTO identity VALUES('queue-v1','do-not-print');
    CREATE TABLE tasks(task TEXT);
    INSERT INTO tasks VALUES('do-not-print');
    CREATE TABLE jobs(state TEXT,lease TEXT);
    INSERT INTO jobs VALUES('leased','do-not-print'),('queued',NULL);`);
  const before = readFileSync(path);
  const status = readStatus(path);
  assert.equal(status.restricted, false);
  assert.equal(status.attention, false);
  assert.equal(status.states.leased, 1);
  assert.doesNotMatch(JSON.stringify(status), /do-not-print/);
  assert.deepEqual(readFileSync(path), before);
  symlinkSync(path, join(dir, "link"));
  for (const p of [dir, join(dir, "link"), join(dir, "missing"), "state.db"])
    assert.throws(() => readStatus(p), /unavailable/);
  db.exec("UPDATE jobs SET state='unknown' WHERE state='leased'");
  assert.equal(readStatus(path).attention, true);
  db.exec("CREATE TABLE case_policy(paused INTEGER)");
  assert.throws(() => readStatus(path), /unavailable/);
  const server = createExplorerServer({ directory: dir });
  await new Promise((resolve) => server.listen(0, "127.0.0.1", resolve));
  t.after(() => server.close());
  const url =
    "http://127.0.0.1:" +
    server.address().port +
    "/queue-status.json?db=" +
    encodeURIComponent(path);
  const r = await fetch(url);
  assert.equal(r.headers.get("cache-control"), "no-store");
  assert.equal(await r.json(), null);
});
