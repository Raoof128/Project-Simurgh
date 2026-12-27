// SPDX-License-Identifier: AGPL-3.0-or-later
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";
import { fileURLToPath } from "node:url";
import { build } from "esbuild";
import { JSDOM } from "jsdom";
import React, { act } from "react";
import { createRoot } from "react-dom/client";
import receipt from "../../../docs/research/OUTSIDE_REPLAY_20_26.json" with { type: "json" };

await build({
  entryPoints: [fileURLToPath(new URL("../src/OutsideReplay.jsx", import.meta.url))],
  outfile: fileURLToPath(new URL("../node_modules/.test-ui/OutsideReplay.mjs", import.meta.url)),
  bundle: true,
  platform: "node",
  format: "esm",
  packages: "external",
});
const { OutsideReplay } = await import("../node_modules/.test-ui/OutsideReplay.mjs");

function mount(t) {
  const dom = new JSDOM('<div id="root"></div>');
  globalThis.window = dom.window;
  globalThis.document = dom.window.document;
  globalThis.IS_REACT_ACT_ENVIRONMENT = true;
  const container = document.getElementById("root");
  const root = createRoot(container);
  t.after(async () => {
    await act(() => root.unmount());
    dom.window.close();
    delete globalThis.IS_REACT_ACT_ENVIRONMENT;
    delete globalThis.document;
    delete globalThis.window;
  });
  return async (props) => {
    await act(() => root.render(React.createElement(OutsideReplay, props)));
    return container;
  };
}

// The JSON ships in the browser bundle. Keep its fields public and match each entry to
// its own archive, including the shared pack outside the numbered phase folders.
test("the replay summary carries only the public fields and the 12 expected roots", () => {
  const archives = {
    "phase-20": "continuity-phase-20/offline-v1",
    "phase-21-capacity": "capacity-phase-21/offline-v1",
    "phase-21-queue": "queue-phase-21/v1",
    "phase-21-openai": "queue-phase-21/safety-case/openai-v1",
    "phase-22": "origin-phase-22/offline-v1",
    "phase-23": "custody-phase-23/offline-v1",
    "phase-24": "origin-phase-24/live-v1",
    "phases-22-to-24-openai": "openai-live-22-24/v1",
    "phase-25-local": "origin-phase-25/local-v1",
    "phase-25-openai": "origin-phase-25/openai-v1",
    "phase-26-local": "origin-phase-26/local-v1",
    "phase-26-openai": "origin-phase-26/openai-v1",
  };
  assert.deepEqual(Object.keys(receipt).sort(), ["checks", "commit", "date", "system", "version"]);
  assert.equal(receipt.version, 1);
  assert.equal(receipt.system, "Linux x86_64");
  assert.match(receipt.commit, /^[a-f0-9]{40}$/);
  assert.deepEqual(receipt.checks.map((c) => c.id).sort(), Object.keys(archives).sort());
  for (const check of receipt.checks) {
    assert.deepEqual(Object.keys(check).sort(), [
      "id",
      "label",
      "phases",
      "root",
      "service_log_lines",
      "verified",
    ]);
    const folder = archives[check.id];
    const root = new URL(`../../../docs/research/${folder}/ROOT.sha256`, import.meta.url);
    assert.equal(check.root, readFileSync(root, "utf8").trim(), check.id);
    const phase = folder.match(/-phase-(\d+)/);
    assert.deepEqual(check.phases, phase ? [Number(phase[1])] : [22, 23, 24]);
    assert.equal(check.service_log_lines, check.id === "phase-23" ? 6 : 0);
    assert.equal(check.verified, true);
  }
});

test("the outside replay shows each check once and opens every associated phase", async (t) => {
  const render = mount(t);
  const opened = [];
  const view = await render({ local: true, openPhase: (id) => opened.push(id) });
  assert.match(view.querySelector("h2").textContent, /Outside replay.*20.*26/);
  assert.match(view.textContent, /12 of 12 checks verified/);
  assert.ok(view.textContent.includes(receipt.system));
  assert.match(view.textContent, /27 Dec 2026/);
  assert.match(view.textContent, /substantive fields.*earlier Linux.*fresh macOS/i);
  assert.match(view.textContent, /no new model inference/i);
  assert.match(view.textContent, /does not establish independent replication/i);
  assert.match(view.textContent, /raw .*private/i);

  const details = view.querySelector("details");
  assert.equal(details.open, false);
  await act(() => details.querySelector("summary").click());
  assert.equal(details.open, true);
  assert.ok(details.textContent.includes(receipt.commit));
  const rows = [...details.querySelectorAll("li")];
  assert.equal(rows.length, 12);
  for (const [i, check] of receipt.checks.entries()) {
    const row = rows[i];
    assert.ok(row.textContent.includes(check.label));
    assert.ok(row.textContent.includes(check.root));
    assert.equal(row.querySelector(".state").textContent, "Verified");
    const buttons = [...row.querySelectorAll("button")];
    assert.deepEqual(
      buttons.map((b) => b.textContent),
      check.phases.map((id) => `Phase ${id}`)
    );
    for (const button of buttons) await act(() => button.click());
  }
  assert.deepEqual(
    opened,
    receipt.checks.flatMap((check) => check.phases)
  );
  assert.equal(rows.filter((row) => row.textContent.includes("stderr")).length, 1);
  assert.match(
    view.textContent,
    /all three.*6 integrity diagnostics.*stderr.*expected service failures/i
  );
});

test("the phase inspector includes shared checks and only the selected phase's roots", async (t) => {
  const render = mount(t);
  for (let phase = 20; phase <= 26; phase++) {
    const view = await render({ local: true, phaseId: String(phase) });
    const checks = receipt.checks.filter((check) => check.phases.includes(phase));
    const details = view.querySelector("details");
    assert.ok(
      details
        .querySelector("summary")
        .textContent.includes(`${checks.length} of ${checks.length} verified`)
    );
    assert.deepEqual(
      [...details.querySelectorAll("li .hash code")].map((node) => node.textContent),
      checks.map((check) => check.root)
    );
    assert.equal(details.textContent.includes("stderr"), phase === 23);
    assert.match(details.textContent, /no new model inference/i);
    assert.equal(details.querySelector("button"), null);
    assert.ok(details.querySelector('a[href="#replicate"]'));
  }
});

test("repository results stay off imports and unrelated or malformed phase ids", async (t) => {
  const render = mount(t);
  const view = await render({ local: true, phaseId: 23 });
  assert.ok(view.textContent.includes("Receiver custody"));
  for (const props of [
    { local: false, phaseId: 23 },
    { local: false },
    {},
    ...[null, 19, "27", "020", "23x", [23]].map((phaseId) => ({ local: true, phaseId })),
  ]) {
    await render(props);
    assert.equal(view.childElementCount, 0);
  }
});
