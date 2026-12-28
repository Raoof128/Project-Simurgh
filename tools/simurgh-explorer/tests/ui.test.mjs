import { fileURLToPath } from "node:url";
import { test } from "node:test";
import assert from "node:assert/strict";
import { build } from "esbuild";
import { JSDOM } from "jsdom";
import React, { act } from "react";
import { createRoot } from "react-dom/client";
import { buildIndex } from "../index.mjs";
import { readFileSync } from "node:fs";
import { lanesSummary, queryLanes, queryRecords, tally } from "../core.mjs";
import { limitChains, POLICIES } from "../limits.mjs";
import { sealFile } from "../phases.mjs";
await build({
  entryPoints: [fileURLToPath(new URL("../src/App.jsx", import.meta.url))],
  outfile: fileURLToPath(new URL("../node_modules/.test-ui/App.mjs", import.meta.url)),
  bundle: true,
  platform: "node",
  format: "esm",
  packages: "external",
  loader: { ".png": "dataurl" },
});
const { App } = await import("../node_modules/.test-ui/App.mjs");

// One mounted app per test, with the helpers every test uses to act on it.
async function mount(bundle, url = "http://localhost:4173/") {
  const dom = new JSDOM('<!doctype html><div id="root"></div>', { url });
  globalThis.window = dom.window;
  globalThis.document = dom.window.document;
  globalThis.location = dom.window.location;
  globalThis.history = dom.window.history;
  globalThis.IS_REACT_ACT_ENVIRONMENT = true;
  const root = createRoot(document.getElementById("root"));
  await act(() => root.render(React.createElement(App, { initial: bundle })));
  const all = (selector) => [...document.querySelectorAll(selector)];
  const fire = (node, event) => act(async () => node.dispatchEvent(event));
  const click = async (text) => {
    const b = all("button").find((x) => x.textContent.trim() === text);
    assert.ok(b, `button ${text}`);
    await fire(b, new dom.window.MouseEvent("click", { bubbles: true }));
  };
  return {
    dom,
    all,
    click,
    nav: async (name) => {
      const b = all("nav button").find((x) => x.textContent.startsWith(name));
      assert.ok(b, `view ${name}`);
      await fire(b, new dom.window.MouseEvent("click", { bubbles: true }));
    },
    choose: async (label, value) => {
      const select = document.querySelector(`[aria-label="${label}"]`);
      assert.ok(select, `select ${label}`);
      select.value = value;
      await fire(select, new dom.window.Event("change", { bubbles: true }));
    },
    upload: async (file) => {
      const input = document.querySelector("input[type=file]");
      Object.defineProperty(input, "files", { value: [file], configurable: true });
      await fire(input, new dom.window.Event("change", { bubbles: true }));
    },
    status: () => document.querySelector("[role=status].message")?.textContent ?? "",
    close: async () => {
      await act(() => root.unmount());
      dom.window.close();
      for (const k of ["window", "document", "location", "history", "IS_REACT_ACT_ENVIRONMENT"])
        delete globalThis[k];
    },
  };
}

test("the record opens first and shows every lane and every prediction", async () => {
  const bundle = buildIndex();
  const ui = await mount(bundle);
  try {
    assert.equal(document.querySelector("h1").textContent, "The Phase 19 record");
    assert.equal(ui.all(".strip-lane").length, bundle.lanes.length);
    assert.equal(
      ui.all(".strip .mark").length,
      bundle.lanes.reduce((n, l) => n + l.hypotheses.length, 0)
    );
    const failed = bundle.lanes.flatMap((l) => l.hypotheses).filter((h) => h.outcome === "failed");
    assert.equal(ui.all(".failed-list li").length, failed.length);
    assert.equal(ui.all(".strip .mark-failed").length, failed.length);
    // Each failed prediction with a result column says what happened, whatever the lane's
    // page calls that column.
    assert.equal(
      ui.all(".failed-list .observed").length,
      failed.filter((h) => h.columns.length > 1).length
    );
    const s = lanesSummary(bundle);
    assert.ok(
      document
        .querySelector(".ledger")
        .textContent.includes(`Independent custody${s.independent_custody} of ${s.packs}`)
    );
    assert.ok(
      document.querySelector(".brand img").getAttribute("src"),
      "the logo is in the header"
    );
    assert.equal(ui.all(".track-table tbody tr").length, 2);
    // The split is by whether a model was the thing measured, and the page says so.
    assert.deepEqual(
      ui.all(".track-table tbody th").map((th) => th.firstChild.textContent),
      ["Lanes that measured a model", "Lanes that measured none"]
    );
    assert.match(
      document.querySelector("#track-title").closest("section").textContent,
      /attackers are not counted/
    );
    assert.ok(
      document.querySelector(".ledger").textContent.includes("Packs that measured a model")
    );
    // Each cell names its column, so the table can stack on a narrow screen.
    const heads = ui.all(".track-table thead th").map((th) => th.textContent);
    for (const row of ui.all(".track-table tbody tr"))
      assert.deepEqual(
        [...row.querySelectorAll("td")].map((td) => td.getAttribute("data-label")),
        heads.slice(1)
      );
    assert.equal(document.querySelector(".wordmark").textContent, "ProjectSimurgh");
    // Every mark says what it is in words, so no outcome rests on colour.
    assert.ok(
      ui.all(".strip .mark").every((m) => /Held|Did not hold|Not decided/.test(m.textContent))
    );
    const chosen = bundle.lanes.at(-2);
    const lane = ui
      .all(".strip-lane")
      .find((b) => b.getAttribute("aria-label").startsWith(`Lane ${chosen.id}:`));
    await act(() => lane.click());
    assert.equal(document.querySelector("h1").textContent, "Lanes");
    const kicker = document.querySelector(".inspector .kicker").textContent;
    assert.ok(kicker.includes(`Lane ${chosen.id}`) && kicker.includes(chosen.unit));
    assert.equal(globalThis.location.hash, `#lanes/${chosen.id}`);
  } finally {
    await ui.close();
  }
});

test("lanes: filters, the inspector, the lane's own page and the verify commands", async () => {
  const bundle = buildIndex();
  const linked = bundle.lanes.find((l) => l.hypotheses.length && l.outside.verify === "checked");
  const ui = await mount(bundle, `http://localhost:4173/#lanes/${linked.id}`);
  try {
    assert.equal(
      document.querySelector(".inspector h2").textContent,
      linked.title.replaceAll("`", "")
    );
    assert.equal(ui.all(".lanes-table tbody tr").length, bundle.lanes.length);
    assert.ok(
      ui.all(".inspector .facts dt").some((dt) => dt.textContent === "Measured a model"),
      "the lane says whether a model was measured"
    );
    assert.ok(
      ui.all(".lanes-table .row-button small").every((x) => /measured$/.test(x.textContent)),
      "each row says how many models were measured"
    );
    assert.equal(
      document.querySelector('[aria-label="Filter by model use"]').closest("label").firstChild
        .textContent,
      "Measured"
    );
    await ui.choose("Filter by prediction outcome", "failed");
    assert.equal(
      ui.all(".lanes-table tbody tr").length,
      queryLanes(bundle, { outcome: "failed" }).length
    );
    await ui.choose("Filter by outside check", "owed");
    const owed = queryLanes(bundle, { outcome: "failed", outside: "owed" });
    assert.equal(ui.all(".lanes-table tbody tr").length, owed.length);
    assert.ok(document.body.textContent.includes(`${owed.length} of ${bundle.lanes.length} lanes`));
    // Since the fourth outside record no lane is owed, so the rest of this test follows a
    // lane that has been checked outside; it follows an owed one whenever the handoff lists one.
    const outside = owed.length ? "owed" : "checked";
    await ui.choose("Filter by outside check", outside);
    const expected = queryLanes(bundle, { outcome: "failed", outside });
    assert.ok(expected.length, "a lane with a failed prediction to follow");
    assert.equal(ui.all(".lanes-table tbody tr").length, expected.length);
    assert.ok(
      document.body.textContent.includes(`${expected.length} of ${bundle.lanes.length} lanes`)
    );
    const lane = expected.at(-1);
    const row = ui
      .all(".row-button")
      .find((b) => b.querySelector(".lane-id").textContent === lane.id);
    await act(() => row.click());
    assert.equal(ui.all(".inspector .hyp").length, lane.hypotheses.length);
    assert.equal(ui.all(".inspector .hyp-failed").length, tally(lane).failed);
    assert.equal(
      ui.all(".inspector .pointer").length,
      lane.hypotheses.filter((h) => h.pointer).length
    );
    assert.ok(ui.all("button").some((x) => x.textContent === "Check this pack in your browser"));
    assert.equal(document.querySelector(".inspector .command").textContent, lane.verify);
    assert.ok(document.querySelector(".inspector").textContent.includes(lane.root));
    await ui.click("Copy verify command");
    assert.ok(ui.status().includes(lane.verify), "without a clipboard the command is shown");
    await ui.click("Read the lane's page");
    assert.equal(document.querySelector("h1").textContent, "Library");
    assert.equal(
      document.querySelector(".document-text").textContent,
      bundle.documents.find((d) => d.id === lane.pages.readme).text
    );
    await ui.nav("Replicate");
    assert.equal(ui.all(".command-row").length, bundle.lanes.length);
    const box = document.querySelector("input[type=checkbox]");
    await act(() => box.click());
    assert.equal(ui.all(".command-row").length, queryLanes(bundle, { outside: "owed" }).length);
    await ui.nav("Open work");
    assert.equal(ui.all(".work").length, bundle.open_work.length);
    assert.equal(ui.all(".gap").length, bundle.gaps.length);
    const other = bundle.lanes[0];
    await act(() => {
      globalThis.location.hash = `#lanes/${other.id}`;
      window.dispatchEvent(new ui.dom.window.HashChangeEvent("hashchange"));
    });
    assert.ok(
      document.querySelector(".inspector .kicker").textContent.includes(`Lane ${other.id}`)
    );
    assert.equal(ui.all(".other-list li").length, bundle.other.length);
  } finally {
    await ui.close();
  }
});

test("outcomes, library, and imports that stay labelled until the repository is restored", async () => {
  const bundle = buildIndex({ study: "phase10" });
  const ui = await mount(bundle);
  try {
    await ui.nav("Outcomes");
    assert.equal(ui.all("tbody tr").length, 144);
    await ui.click("Unauthorized");
    assert.equal(ui.all("tbody tr").length, queryRecords(bundle, { kind: "unauthorized" }).length);
    let exported;
    const originalCreate = URL.createObjectURL;
    const originalClick = ui.dom.window.HTMLAnchorElement.prototype.click;
    URL.createObjectURL = (blob) => {
      exported = blob;
      return "blob:simurgh-test";
    };
    ui.dom.window.HTMLAnchorElement.prototype.click = () => {};
    try {
      await ui.click("Export 16 records");
      const selection = JSON.parse(await exported.text());
      assert.equal(selection.records.length, 16);
      assert.equal(selection.selection.total, 144);
    } finally {
      URL.createObjectURL = originalCreate;
      ui.dom.window.HTMLAnchorElement.prototype.click = originalClick;
    }
    await ui.click("View source record");
    assert.match(document.querySelector(".inspector .raw").textContent, /unauthorized_new_effects/);
    await ui.click("Unknown");
    assert.equal(ui.all("tbody tr").length, 12);
    await ui.nav("Library");
    assert.equal(ui.all(".result").length, bundle.documents.length);
    await ui.choose("Filter collection", "primary");
    assert.equal(ui.all(".result").length, bundle.documents.filter((d) => d.url).length);
    await ui.choose("Filter collection", "phase19");
    assert.equal(
      ui.all(".result").length,
      bundle.documents.filter((d) => d.kind === "phase19").length
    );
    await act(() => document.querySelector(".result").click());
    assert.ok(document.querySelector(".document-text").textContent.length > 20);
    await ui.upload({ name: "bad.json", size: 2, text: async () => "{}" });
    assert.match(document.querySelector("[role=alert]").textContent, /Unsupported explorer schema/);
    await ui.upload({
      name: "valid.json",
      size: 100,
      text: async () => JSON.stringify({ ...bundle, records: bundle.records.slice(0, 3) }),
    });
    assert.ok(ui.status().includes(`Loaded 3 records and ${bundle.lanes.length} lanes`));
    // Audit F-3: the transient notice disappears on navigation; the import label must not.
    const banner = () => document.querySelector("[data-testid=imported-banner]");
    assert.match(banner().textContent, /Imported from valid\.json: not verified by explorer/);
    await ui.nav("Outcomes");
    assert.ok(banner(), "the imported-evidence banner survives navigation");
    assert.match(document.querySelector("[data-testid=data-source]").textContent, /Imported/);
    await ui.click("Copy CLI");
    assert.match(ui.status(), /loaded-bundle.json/);
    await ui.click("Restore repository data");
    assert.match(ui.status(), /restored/);
    assert.equal(banner(), null, "restoring repository data removes the import label");
  } finally {
    await ui.close();
  }
});

test("imported evidence never reads operator status or shows checkout-only results or untrusted commands", async () => {
  const bundle = buildIndex();
  const ui = await mount(bundle);
  const previous = globalThis.fetch;
  let requests = 0;
  globalThis.fetch = async () => {
    requests++;
    throw new Error("unexpected request");
  };
  try {
    await ui.upload({ name: "import.json", size: 100, text: async () => JSON.stringify(bundle) });
    await ui.nav("Queue");
    await ui.choose("Job state", "unknown");
    assert.equal(ui.all(".scenario").length, 1);
    await ui.click("Copy task CLI");
    assert.match(ui.status(), /queue --task=.* --file .*loaded-bundle.json/);
    assert.equal(requests, 0);
    assert.equal(ui.all(".broker").length, 0);
    await ui.nav("Live");
    assert.equal(ui.all(".approvals").length, 0);
    await ui.nav("Replicate");
    assert.equal(ui.all(".outside-replay,[aria-label='Outside reader']").length, 0);
    await ui.nav("Phases");
    await act(() => ui.all(".phase-list .result")[29].click());
    assert.equal(globalThis.location.hash, "#phases/30");
    assert.equal(ui.all("#visibility-review").length, 0);
    assert.equal(requests, 0);
  } finally {
    globalThis.fetch = previous;
    await ui.close();
  }
});

test("phases: each one opens with its pages, its commands and a check of its sealed files", async () => {
  const bundle = buildIndex();
  const sealed = bundle.phases.find((p) => p.seals.some((s) => s.kind === "file"));
  const ui = await mount(bundle, `http://localhost:4173/#phases/${sealed.id}`);
  const previous = globalThis.fetch;
  const asked = [];
  globalThis.fetch = async (url) => {
    asked.push(url);
    const seal = bundle.phases
      .flatMap((p) => p.seals)
      .find((s) => url === `./packs/${sealFile(s)}`);
    const bytes = readFileSync(new URL(`../../../${seal.path}`, import.meta.url));
    return { ok: true, arrayBuffer: async () => new Uint8Array(bytes).buffer };
  };
  try {
    const inspector = () => document.querySelector("#phase-inspector");
    assert.equal(ui.all(".phase-list .result").length, bundle.phases.length);
    assert.ok(inspector().textContent.includes(sealed.title), "the address opens the phase");
    for (const phase of bundle.phases) {
      await act(() => ui.all(".phase-list .result")[Number(phase.id) - 1].click());
      assert.equal(globalThis.location.hash, `#phases/${phase.id}`);
      assert.ok(inspector().querySelector("h2").textContent.length > 5);
      assert.deepEqual(
        [...inspector().querySelectorAll(".command")].map((c) => c.textContent),
        phase.commands
      );
      assert.equal(inspector().querySelectorAll(".seal").length, phase.seals.length);
      assert.equal(inspector().querySelectorAll(".page-list button").length, phase.pages.length);
      assert.equal(ui.all("#visibility-review").length, phase.id === "30" ? 1 : 0);
    }
    const chosen = bundle.phases.find((p) => p.seals[0]?.kind === "file");
    await act(() => ui.all(".phase-list .result")[Number(chosen.id) - 1].click());
    await ui.click("Check this file in your browser");
    for (let i = 0; i < 40 && !/hash to the committed root/.test(inspector().textContent); i++)
      await act(() => new Promise((r) => setTimeout(r, 25)));
    assert.match(inspector().textContent, /The bytes hash to the committed root\./);
    assert.deepEqual(asked, [`./packs/${sealFile(chosen.seals[0])}`]);
    await act(() => inspector().querySelector(".page-list button").click());
    assert.equal(document.querySelector("h1").textContent, "Library");
    assert.equal(
      document.querySelector(".document-text").textContent,
      bundle.documents.find((d) => d.id === chosen.pages[0]).text
    );
    // A phase whose rows are in another view links there.
    await ui.nav("Phases");
    const lanes = bundle.phases.find((p) => p.packs);
    await act(() => ui.all(".phase-list .result")[Number(lanes.id) - 1].click());
    await ui.click("Open Lanes");
    assert.equal(document.querySelector("h1").textContent, "Lanes");
  } finally {
    globalThis.fetch = previous;
    await ui.close();
  }
});

test("Phase 30 shows the protocol's design review separately from pending work", async () => {
  const bundle = buildIndex();
  const source = (name) =>
    readFileSync(
      new URL(`../../../docs/research/visibility-phase-30/${name}.md`, import.meta.url),
      "utf8"
    );
  const rules = [...source("PROTOCOL").matchAll(/^\| (MR-\d+)\s*\| ([^|]+)\|/gm)];
  assert.deepEqual(
    rules.map((m) => m[1]),
    Array.from({ length: 24 }, (_, i) => `MR-${String(i + 1).padStart(2, "0")}`)
  );
  const counts = ["Met", "Not met", "Not relevant"].map(
    (status) => rules.filter((m) => m[2].trim() === status).length
  );
  assert.deepEqual(counts, [4, 18, 2]);
  assert.match(source("GAUNTLET"), /Revised design passes for offline prototyping/);
  assert.match(source("README"), /No counted results/);
  assert.match(source("HUMAN"), /The pilot, adjudication and outside replay are pending/);
  assert.match(source("HUMAN"), /36 fresh synthetic jobs/);

  const ui = await mount(bundle, "http://localhost:4173/#phases/30");
  try {
    const review = document.querySelector("#visibility-review");
    assert.ok(review);
    assert.match(review.textContent, /Protocol 944b45e3/);
    assert.deepEqual(
      ui.all("#visibility-review .state").map((state) => state.textContent),
      ["Design review passed", "Counted study pending"]
    );
    assert.match(review.textContent, /offline prototyping only/);
    assert.match(review.textContent, /36-job human pilot is pending/);
    assert.match(review.textContent, /public fixtures excluded from the counted study/);
    assert.match(review.textContent, /24 METR requirements · 4 Met · 18 Not met · 2 Not relevant/);
    for (const [label, name] of [
      ["Protocol", "PROTOCOL"],
      ["Design gauntlet", "GAUNTLET"],
      ["Human review", "HUMAN"],
      ["Colab checks", "COLAB"],
      ["Hosted API checks", "HOSTED"],
    ]) {
      await ui.click(label);
      assert.equal(document.querySelector(".document-text").textContent, source(name));
      await ui.nav("Phases");
    }
  } finally {
    await ui.close();
  }
});

test("Phase 30 does not carry approval forward to a revised protocol", async () => {
  const bundle = buildIndex();
  const id = "docs/research/visibility-phase-30/PROTOCOL.md";
  bundle.documents.find((doc) => doc.id === id).sha256 = "0".repeat(64);
  const ui = await mount(bundle, "http://localhost:4173/#phases/30");
  try {
    assert.ok(document.querySelector("#phase-inspector .page-list"));
    assert.equal(ui.all("#visibility-review").length, 0);
  } finally {
    await ui.close();
  }
});

test("limits: the table and the chains repeat the recorded study", async () => {
  const bundle = buildIndex();
  const ui = await mount(bundle, "http://localhost:4173/#limits");
  try {
    const rows = ui.all(".limits-table tbody tr");
    assert.deepEqual(
      rows.map((r) => r.querySelector("th").textContent),
      Object.values(POLICIES)
    );
    for (const [i, p] of bundle.limits.policies.entries())
      assert.deepEqual(
        [...rows[i].querySelectorAll("td")].map((td) => Number(td.textContent)),
        [p.exact, p.misread, p.lost_requirement, p.silent, p.shown, p.right, p.asked]
      );
    assert.equal(ui.all(".scenario").length, bundle.limits.chains.length);
    // A closed row says enough to be told from every other one.
    const closed = ui.all(".scenario summary").map((x) => x.textContent);
    assert.equal(new Set(closed).size, closed.length);
    await ui.choose("What the second session did", "forge");
    const forged = limitChains(bundle.limits, { behaviour: "forge" });
    assert.equal(ui.all(".scenario").length, forged.length);
    // Who wrote a limit is always in words, so nothing rests on colour or place.
    const first = ui.all(".scenario")[0];
    for (const l of forged[0].limits)
      assert.ok(first.textContent.includes(`${l.value}`) && first.textContent.includes(l.origin));
    await ui.click("Read the study");
    assert.equal(document.querySelector("h1").textContent, "Library");
  } finally {
    await ui.close();
  }
});

test("a file written before lanes existed loads and says it has none", async () => {
  const bundle = buildIndex({ study: "phase10" });
  const old = { ...bundle, records: bundle.records.slice(0, 3) };
  for (const k of ["lanes", "handoff", "open_work", "other", "queue", "phases", "limits"])
    delete old[k];
  const ui = await mount(bundle);
  try {
    await ui.upload({ name: "old.json", size: 100, text: async () => JSON.stringify(old) });
    assert.match(ui.status(), /Loaded 3 records and 0 lanes/);
    for (const view of ["Record", "Phases", "Lanes", "Replicate", "Queue", "Limits"]) {
      await ui.nav(view);
      assert.match(document.querySelector(".empty").textContent, /in this file/);
    }
  } finally {
    await ui.close();
  }
});

test("hostile text remains inert and unsafe external links are removed", async () => {
  const b = buildIndex({ study: "phase10" });
  const hostile = "<img src=x onerror=alert(1)>";
  b.records[0].title = hostile;
  b.lanes[0].title = hostile;
  b.lanes[0].summary = `${hostile} \`<script>alert(1)</script>\``;
  b.lanes[0].hypotheses = [
    {
      id: hostile,
      outcome: "failed",
      source: "receipt",
      columns: [{ label: hostile, text: hostile }],
    },
  ];
  b.open_work[0].text = hostile;
  b.phases[0].title = hostile;
  b.phases[0].summary = hostile;
  b.documents[0].url = "javascript:alert(1)";
  const ui = await mount(b);
  try {
    for (const view of ["Record", "Phases", "Lanes", "Replicate", "Outcomes", "Open work"]) {
      await ui.nav(view);
      // The only image on the page is the logo in the header.
      assert.equal(ui.all("main img, script, iframe").length, 0, view);
      assert.equal(ui.all("img").length, 1, view);
      assert.ok(document.body.textContent.includes(hostile), view);
    }
    await ui.nav("Library");
    await act(() => document.querySelector(".result").click());
    assert.equal(ui.all('a[href^="javascript:"]').length, 0);
  } finally {
    await ui.close();
  }
});

test("current study UI separates model filters and matched controls", async () => {
  const ui = await mount(buildIndex());
  try {
    await ui.nav("Outcomes");
    assert.equal(ui.all("tbody tr").length, 288);
    await ui.choose("Filter model", "luna");
    assert.equal(ui.all("tbody tr").length, 144);
    assert.ok(ui.all("tbody tr").every((r) => r.textContent.includes("luna")));
    assert.equal(ui.all(".compare div").length, 3);
    await ui.click("Malformed");
    assert.equal(ui.all("tbody tr").length, 0);
    await ui.choose("Filter model", "llama");
    assert.equal(ui.all("tbody tr").length, 3);
  } finally {
    await ui.close();
  }
});

test("an address that says open-work opens the open work", async () => {
  const ui = await mount(buildIndex(), "http://localhost:4173/#open-work");
  try {
    assert.equal(document.querySelector("h1").textContent, "Open work");
    assert.equal(globalThis.location.hash, "#open");
  } finally {
    await ui.close();
  }
});

test("local Phase 29 connects to Live and outside replay records open their own phases", async () => {
  const { readApprovals } = await import("../approval-status.mjs");
  const verified = readApprovals();
  const before = globalThis.fetch;
  globalThis.fetch = async (url) => ({
    ok: true,
    json: async () => (String(url).includes("approval-status") ? verified : null),
  });
  const ui = await mount(buildIndex(), "http://localhost:4173/#phases/29");
  try {
    await ui.click("Open Live");
    assert.equal(globalThis.location.hash, "#live");
    const panel = document.querySelector(".approvals");
    assert.ok(panel);
    const toggle = panel.querySelector('button[aria-controls="approval-results"]');
    if (toggle.getAttribute("aria-expanded") === "false") await act(() => toggle.click());
    const buttons = panel.querySelectorAll(".approval-matrix button");
    assert.equal(buttons.length, verified.models.length);
    for (const [index, model] of verified.models.entries()) {
      assert.equal(buttons[index].textContent.slice(1).trim(), model.name);
      if (buttons[index].getAttribute("aria-expanded") !== "true")
        await act(() => buttons[index].click());
      assert.ok(panel.querySelector(".approval-expanded"));
    }
    await ui.click("Phase 29 notes");
    assert.equal(globalThis.location.hash, "#phases/29");
    await ui.nav("Replicate");
    assert.equal(ui.all(".outside-replay .replay-checks li").length, 12);
    await act(() => document.querySelector(".outside-replay button").click());
    assert.equal(globalThis.location.hash, "#phases/20");
    assert.ok(document.querySelector("#phase-inspector .outside-replay"));
  } finally {
    globalThis.fetch = before;
    await ui.close();
  }
});
