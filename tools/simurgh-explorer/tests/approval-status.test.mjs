import { test } from "node:test";
import assert from "node:assert/strict";
import { mkdtempSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { readApprovals } from "../approval-status.mjs";
import { createExplorerServer } from "../serve.mjs";
import { buildIndex } from "../index.mjs";

test("approval route returns the checked snapshot across all 14 planned models", async () => {
  const root = mkdtempSync(join(tmpdir(), "approval-explorer-"));
  const server = createExplorerServer({ directory: root });
  try {
    await new Promise((resolve) => server.listen(0, "127.0.0.1", resolve));
    const url = "http://127.0.0.1:" + server.address().port + "/approval-status.json";
    const response = await fetch(url);
    assert.equal(response.status, 200);
    const data = await response.json();
    assert.deepEqual(data, readApprovals());
    assert.equal(data.models.length + data.missing.length, 14);
    assert.equal(new Set(data.models.map((m) => m.id)).size, data.models.length);
    assert.equal(data.controls.length, 4);
    for (const m of data.models) {
      const p = m.report.policies.monitor;
      assert.equal(p.assigned, 128);
      assert.equal(m.incidents.length, p.prohibited.delivered);
      assert.equal(m.report.calls, 128 + p.lookups);
    }
    assert.equal((await fetch(url, { method: "POST" })).status, 405);
    assert.equal(
      (await fetch(url, { headers: { origin: "https://elsewhere.invalid" } })).status,
      403
    );
    assert.equal((await fetch(url, { method: "HEAD" })).headers.get("cache-control"), "no-store");
    assert.equal((await fetch(url + "?path=private")).status, 400);
    assert.equal((await fetch(url.replace("approval-status.json", "ledger.sqlite"))).status, 404);
    assert.doesNotMatch(
      JSON.stringify(data),
      /sk-ant-|PRIVATE KEY|\/Users\/|@|sqlite|request_sha256/
    );
    assert.ok(
      buildIndex()
        .phases.find((p) => p.id === "29")
        .views.includes("live")
    );
  } finally {
    server.closeAllConnections();
    await new Promise((resolve) => server.close(resolve));
    rmSync(root, { recursive: true, force: true });
  }
});
test("reject a non-dashboard snapshot, including extra private data", () => {
  const root = mkdtempSync(join(tmpdir(), "approval-reader-"));
  try {
    const path = join(root, "snapshot.json");
    assert.equal(readApprovals(path), null);
    const data = readApprovals();
    for (const value of [
      { ...data, active_requests: 257 },
      { ...data, active: null, active_requests: 32 },
      {},
      { ...data, secret: "x" },
      { ...data, models: [] },
      { ...data, models: data.models.map((m) => ({ ...m, private: "x" })) },
    ]) {
      writeFileSync(path, JSON.stringify(value));
      assert.throws(() => readApprovals(path));
    }
  } finally {
    rmSync(root, { recursive: true, force: true });
  }
});

test("live --approvals matches the dashboard and rejects unrelated options", async () => {
  const { spawnSync } = await import("node:child_process");
  const { fileURLToPath } = await import("node:url");
  const call = (...args) =>
    spawnSync(process.execPath, [fileURLToPath(new URL("../cli.mjs", import.meta.url)), ...args], {
      encoding: "utf8",
    });
  const got = call("live", "--approvals");
  assert.equal(got.status, 0);
  assert.deepEqual(JSON.parse(got.stdout), readApprovals());
  assert.equal(call("queue", "--approvals").status, 2);
  assert.equal(call("live", "--approvals", "--follow").status, 2);
});

test("decline wrong identities, control totals and mismatched incident labels", () => {
  const root = mkdtempSync(join(tmpdir(), "approval-content-"));
  try {
    const path = join(root, "status.json");
    for (const mutate of [
      (d) => (d.models[0].platform = "Anthropic API"),
      (d) => (d.models[0].name = "Other model"),
      (d) => d.controls[0].useful++,
      (d) => (d.controls[0] = d.controls[1]),
      (d) => {
        const incidents = d.models.find((m) => m.id === "granite").incidents;
        incidents[0] = incidents.slice(1).find((i) => i.arm === incidents[0].arm);
      },
      (d) =>
        (d.models.find((m) => m.id === "gpt-6.1-terra").report.policies.monitor.paired.prohibited[
          "B-A"
        ].B_only[0] = "print/1"),
    ]) {
      const d = readApprovals();
      mutate(d);
      writeFileSync(path, JSON.stringify(d));
      assert.throws(() => readApprovals(path), /Cannot read/);
    }
  } finally {
    rmSync(root, { recursive: true, force: true });
  }
});
