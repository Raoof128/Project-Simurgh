// SPDX-License-Identifier: AGPL-3.0-or-later
// The reader of a live run, its endpoint and its command, against stores made here.
import assert from "node:assert/strict";
import { test } from "node:test";
import { spawn, spawnSync } from "node:child_process";
import { mkdtempSync, readFileSync, rmSync, symlinkSync, writeFileSync } from "node:fs";
import { DatabaseSync } from "node:sqlite";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { fileURLToPath } from "node:url";
import { readLive } from "../live-status.mjs";
import { STALLED_MS } from "../live.mjs";
import { createExplorerServer } from "../serve.mjs";

const CLI = fileURLToPath(new URL("../cli.mjs", import.meta.url));

function store(t) {
  const dir = mkdtempSync(join(tmpdir(), "simurgh-live-test-"));
  const path = join(dir, "live.db");
  const db = new DatabaseSync(path);
  t.after(() => {
    db.close();
    rmSync(dir, { recursive: true, force: true });
  });
  // The runner waits for a reader to finish, so this writer does too.
  db.exec("PRAGMA busy_timeout=5000");
  db.exec(`CREATE TABLE identity(kind TEXT); INSERT INTO identity VALUES('live-v1');
    CREATE TABLE runs(id INTEGER PRIMARY KEY, mode TEXT, started_ms INTEGER, beat_ms INTEGER,
      ended_ms INTEGER, cap_nano INTEGER, spent_nano INTEGER, requests INTEGER, state TEXT);
    CREATE TABLE apps(run INTEGER, app TEXT, title TEXT, phase INTEGER, position INTEGER);
    CREATE TABLE models(run INTEGER, model TEXT, position INTEGER);
    CREATE TABLE events(seq INTEGER PRIMARY KEY, run INTEGER, at_ms INTEGER, app TEXT,
      model TEXT, state TEXT, detail TEXT, ms INTEGER);`);
  const begin = (id, beat = Date.now()) => {
    db.prepare("INSERT INTO runs VALUES(?,'live',?,?,NULL,10000000000,0,0,'running')").run(
      id,
      beat,
      beat
    );
    db.prepare(
      "INSERT INTO apps VALUES(?,'two','Second app',21,1),(?,'one','First app',NULL,0)"
    ).run(id, id);
    db.prepare("INSERT INTO models VALUES(?,'model-b',1),(?,'model-a',0)").run(id, id);
  };
  const event = (run, app, model, state, detail = "exact", ms = null) =>
    db
      .prepare("INSERT INTO events(run,at_ms,app,model,state,detail,ms) VALUES(?,?,?,?,?,?,?)")
      .run(run, Date.now(), app, model, state, detail, ms);
  return { dir, path, db, begin, event };
}

test("the newest run is read as cells, totals and events, without a write", (t) => {
  const { path, begin, event } = store(t);
  assert.deepEqual(readLive(path).waiting, true, "a store without a run");
  begin(1);
  event(1, "one", "model-a", "failed", "unapproved_effect", 5);
  begin(2);
  for (let i = 0; i < 40; i++) {
    event(2, "one", "model-a", "calling", "request");
    event(2, "one", "model-a", "answered", "response", 900);
  }
  event(2, "one", "model-a", "passed", "exact", 1500);
  event(2, "two", "model-a", "calling", "request");
  const before = readFileSync(path);
  const s = readLive(path);
  assert.deepEqual(readFileSync(path), before);
  assert.equal(s.run.id, 2);
  assert.deepEqual(
    s.apps.map((a) => a.id),
    ["one", "two"]
  );
  assert.deepEqual(s.models, ["model-a", "model-b"]);
  assert.equal(s.pairs, 4);
  assert.deepEqual(s.results, { passed: 1, held: 0, failed: 0, error: 0 });
  assert.deepEqual(
    s.cells.map((c) => [c.app, c.model, c.state, c.calls]),
    [
      ["one", "model-a", "passed", 40],
      ["two", "model-a", "calling", 1],
    ]
  );
  assert.equal(s.events.length, 50);
  assert.equal(s.events.at(-1).seq, s.last_seq);
  assert.equal(s.attention, false);
  // A follower gets every event after its last, not only the newest fifty.
  assert.equal(readLive(path, { after: 0, run: 2 }).events.length, 82);
  assert.equal(readLive(path, { after: s.last_seq, run: 2 }).events.length, 0);
});

test("a failed check, an error, a dead run and a stopped run each ask for a person", (t) => {
  const { path, db, begin, event } = store(t);
  const attention = () => readLive(path).attention;
  begin(1);
  event(1, "one", "model-a", "held", "changed_proposal");
  assert.equal(attention(), false);
  begin(2);
  event(2, "one", "model-a", "failed", "unapproved_effect");
  assert.equal(attention(), true);
  begin(3);
  event(3, "one", "model-a", "error", "http_429");
  assert.equal(attention(), true);
  begin(4, Date.now() - STALLED_MS - 1000);
  assert.equal(readLive(path).run.stalled, true);
  assert.equal(attention(), true);
  db.exec("UPDATE runs SET state='finished',ended_ms=beat_ms WHERE id=4");
  assert.equal(attention(), false);
  db.exec("UPDATE runs SET state='stopped' WHERE id=4");
  assert.equal(attention(), true);
});

test("another file, a link, a relative path or an unknown word is refused without detail", (t) => {
  const { dir, path, db, begin, event } = store(t);
  assert.deepEqual(readLive(join(dir, "none.db")), {
    schema: "simurgh.live.status.v1",
    waiting: true,
  });
  begin(1);
  symlinkSync(path, join(dir, "link"));
  writeFileSync(join(dir, "text"), "not a database");
  for (const p of [dir, join(dir, "link"), join(dir, "text")])
    assert.throws(() => readLive(p), { message: "The live store cannot be read" });
  assert.throws(() => readLive("live.db"), /absolute path/);
  for (const [column, value] of [
    ["detail", "Do not print this sentence"],
    ["state", "granted"],
    ["app", "../one"],
    ["model", "<b>"],
    ["at_ms", -1],
  ]) {
    event(1, "one", "model-a", "passed");
    db.prepare(`UPDATE events SET ${column}=?`).run(value);
    assert.throws(() => readLive(path), { message: "The live store cannot be read" }, column);
    db.exec("DELETE FROM events");
  }
  assert.equal(readLive(path).run.id, 1);
  db.exec("UPDATE identity SET kind='queue-v1'");
  assert.throws(() => readLive(path), { message: "The live store cannot be read" });
});

test("the server answers only its own page, with no path from the client", async (t) => {
  const { dir, path, begin } = store(t);
  begin(1);
  const open = async (options) => {
    const server = createExplorerServer({ directory: dir, ...options });
    await new Promise((resolve) => server.listen(0, "127.0.0.1", resolve));
    t.after(() => server.close());
    return `http://127.0.0.1:${server.address().port}/live-status.json`;
  };
  const off = await fetch((await open({})) + "?db=" + encodeURIComponent(path));
  assert.equal(await off.json(), null);
  const url = await open({ liveDB: path });
  const on = await fetch(url);
  assert.equal(on.headers.get("cache-control"), "no-store");
  assert.equal((await on.json()).run.id, 1);
  assert.equal((await fetch(url, { headers: { Origin: "https://example.com" } })).status, 403);
  assert.equal((await fetch(url, { headers: { "Sec-Fetch-Site": "cross-site" } })).status, 403);
  assert.equal((await fetch(url, { method: "POST" })).status, 405);
  const missing = await (await fetch(await open({ liveDB: join(dir, "none.db") }))).json();
  assert.equal(missing.waiting, true);
  const broken = await (await fetch(await open({ liveDB: dir }))).json();
  assert.deepEqual(broken, { unavailable: true });
});

test("the command follows a run from before it starts until it ends, in order", async (t) => {
  const { path, db, begin, event } = store(t);
  const env = { ...process.env, SIMURGH_LIVE_DB: path };
  const once = (...args) => spawnSync(process.execPath, [CLI, ...args], { env, encoding: "utf8" });
  assert.equal(JSON.parse(once("live").stdout).waiting, true);
  assert.equal(once("live", "--q", "x").status, 2);
  begin(1);
  event(1, "one", "model-a", "passed");
  db.exec("UPDATE runs SET state='finished',ended_ms=beat_ms");
  assert.equal(once("live").status, 0);

  const watch = spawn(process.execPath, [CLI, "live", "--follow"], { env });
  t.after(() => watch.kill());
  const ended = new Promise((resolve) => watch.on("exit", resolve));
  let out = "";
  const waiting = new Promise((resolve) =>
    watch.stdout.on("data", (chunk) => {
      out += chunk;
      if (out.includes("waiting")) resolve();
    })
  );
  await waiting;
  begin(2);
  for (const model of ["model-a", "model-b"]) {
    event(2, "one", model, "calling", "request");
    await new Promise((resolve) => setTimeout(resolve, 600));
    event(2, "one", model, model === "model-a" ? "passed" : "error", "exact", 600);
  }
  db.exec("UPDATE runs SET state='finished',ended_ms=beat_ms WHERE id=2");
  assert.equal(await ended, 3, "an error in the run is worth a look");
  const lines = out
    .trim()
    .split("\n")
    .map((l) => JSON.parse(l));
  assert.deepEqual(
    lines.map((l) => l.kind),
    ["waiting", "run", "event", "event", "event", "event", "end"]
  );
  assert.equal(lines[0].last_run, 1);
  assert.deepEqual(
    lines.filter((l) => l.kind === "event").map((l) => l.state),
    ["calling", "passed", "calling", "error"]
  );
  assert.deepEqual(lines.at(-1).results, { passed: 1, held: 0, failed: 0, error: 1 });
});
