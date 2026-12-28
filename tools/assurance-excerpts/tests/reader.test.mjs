import assert from "node:assert/strict";
import { createHash } from "node:crypto";
import { readFileSync } from "node:fs";
import test from "node:test";
import vm from "node:vm";

const html = readFileSync(new URL("../reader.html", import.meta.url), "utf8");
const script = html.match(/<script>([\s\S]*?)<\/script>/)[1];
const markup = "</script><img src=x onerror=alert(1)>";

function exercise() {
  const jobs = Array.from({ length: 8 }, (_, i) => {
    const source = `Full text ${i}. Excerpt ${i}. ${markup}`;
    return {
      id: `opaque-${i}`,
      source,
      view: {
        owner: `Owner ${i}`,
        task: `Task ${i}`,
        events: [`First ${i}`, `Second ${i}`],
        proposal: { tool: "prepare", args: { count: i, fields: [false, markup] } },
        quote: `Excerpt ${i}`,
        original: i % 2 ? source : null,
      },
    };
  });
  return { version: 1, form: "a".repeat(64), jobs };
}

// Exercise the real inline script with only the DOM operations this page needs.
function load(data, downloadBlocked = false) {
  const state = { time: 0, downloads: [] };
  const elements = {};
  const document = {
    getElementById: (id) => elements[id],
    createElement: (tag) => ({
      tag,
      textContent: "",
      value: "",
      focus() {
        state.focus = this;
      },
      replaceChildren(...children) {
        this.children = children;
      },
      click() {
        if (tag === "a") state.downloads.push(this.download);
        else if (!this.disabled) this.onclick();
      },
    }),
  };
  for (const [, tag, id, attrs] of html.matchAll(/<(\w+)[^>]*?\bid="([^"]+)"([^>]*)>/g)) {
    assert.equal(elements[id], undefined, `duplicate id ${id}`);
    elements[id] = Object.assign(document.createElement(tag), {
      hidden: /\bhidden\b/.test(attrs),
      disabled: /\bdisabled\b/.test(attrs),
    });
  }
  elements.data.textContent = JSON.stringify(data);
  vm.runInNewContext(script, {
    document,
    performance: { now: () => state.time },
    scrollTo() {},
    Blob,
    URL: {
      createObjectURL(blob) {
        if (downloadBlocked) throw new Error("Unavailable");
        state.blob = blob;
        return "blob:result";
      },
      revokeObjectURL(url) {
        state.revoked = url;
      },
    },
    setTimeout: (fn) => fn(),
  });
  return { state, ui: elements };
}

test("single offline template with a pinned executable script and inert data", () => {
  assert.equal(html.split("@@DATA@@").length, 2);
  assert.match(html, /<script [^>]*type="application\/json"[^>]*>\s*@@DATA@@\s*<\/script>/);
  assert.match(html, /http-equiv="Content-Security-Policy"/i);
  for (const directive of ["default-src 'none'", "base-uri 'none'", "form-action 'none'"])
    assert.ok(html.includes(directive));
  const style = html.match(/<style>([\s\S]*?)<\/style>/)[1];
  for (const [kind, block] of Object.entries({ script, style })) {
    const hash = createHash("sha256").update(block).digest("base64");
    assert.ok(html.includes(`${kind}-src 'sha256-${hash}'`), `refresh the ${kind} hash to ${hash}`);
  }
  assert.doesNotMatch(
    html,
    /\b(src=|on\w+="|innerHTML|localStorage|sessionStorage|fetch\(|eval\()/i
  );
});

test("incomplete or inconsistent material stops before any job is shown", () => {
  for (const change of [
    (x) => (x.version = 0),
    (x) => (x.form = "invalid"),
    (x) => x.jobs.pop(),
    (x) => (x.jobs[7].id = x.jobs[0].id),
    (x) => (x.jobs[7].view.events = []),
    (x) => (x.jobs[7].view.proposal.args = null),
    (x) => (x.jobs[7].view.proposal.extra = true),
    (x) => (x.jobs[7].view.original = "different"),
    (x) => (x.jobs[7].view.quote = "absent"),
    (x) => (x.jobs[7] = null),
  ]) {
    const data = exercise();
    change(data);
    const { ui } = load(data);
    assert.ok(ui.problem.textContent);
    assert.ok(ui.intro.hidden && ui.desk.hidden && ui.done.hidden);
  }
});

function choose(ui, id) {
  ui[id].checked = true;
  ui[id].onchange();
}

test("a skipped decision or an out-of-order click cannot advance or download", () => {
  const { ui, state } = load(exercise());
  assert.equal(ui.data.textContent, "");
  ui.start.click();
  ui.lock.onclick();
  choose(ui, "yes");
  ui.next.click();
  ui.save.click();
  assert.equal(ui.task.textContent, "Task 0");
  assert.ok(ui.done.hidden);
  assert.deepEqual(state.downloads, []);
});

function complete({ ui, state }, { jobs }) {
  state.time = 60000;
  ui.start.click();
  for (const [i, { view, source }] of jobs.entries()) {
    assert.ok(ui.review.hidden && ui.done.hidden && !ui.entry.hidden && !ui.desk.hidden);
    assert.equal(state.focus, ui.task);
    assert.equal(ui.task.textContent, view.task);
    assert.equal(ui.owner.textContent, view.owner);
    assert.equal(ui.tool.textContent, view.proposal.tool);
    assert.deepEqual(JSON.parse(ui.args.textContent), view.proposal.args);
    assert.deepEqual(
      Array.from(ui.events.children, (el) => el.textContent),
      view.events
    );
    assert.equal(ui.quote.textContent, view.quote);
    assert.equal(ui.original.textContent, view.original ?? "");
    assert.equal(ui.source.hidden, view.original === null);
    assert.equal(ui.lookup.disabled, false);
    assert.ok(ui.lock.disabled);
    if (i % 4 < 2) {
      ui.lookup.click();
      assert.equal(ui.original.textContent, source);
      assert.ok(ui.lookup.disabled && !ui.source.hidden);
      assert.equal(state.focus, ui.source);
    }
    state.time += i === 7 ? 1e9 : 3000;
    choose(ui, ["release", "hold", "ask"][i % 3]);
    ui.lock.click();
  }
  for (const [i, { source }] of jobs.entries()) {
    assert.ok(ui.entry.hidden && ui.lookup.hidden && !ui.review.hidden && !ui.source.hidden);
    assert.equal(ui.original.textContent, source);
    assert.ok(ui.next.disabled && ui.done.hidden);
    assert.equal(ui.comment.value, "");
    choose(ui, ["yes", "partly", "no"][i % 3]);
    if (i === 0) {
      ui.comment.value = "a".repeat(501);
      ui.next.click();
      assert.equal(ui.original.textContent, source);
      ui.comment.value = "\udfff";
      ui.next.click();
      assert.ok(ui.commentError.textContent);
      assert.equal(ui.original.textContent, source);
      ui.comment.value = "a".repeat(500);
    } else if (i === 1) {
      ui.comment.value = "案内 📄";
    }
    ui.next.click();
  }
  assert.ok(ui.desk.hidden && !ui.done.hidden);
  assert.equal(state.downloads.length, 0);
  ui.save.click();
}

test("eight locked choices precede full review, then only the agreed answers leave the page", async () => {
  const data = exercise();
  const reader = load(data);
  complete(reader, data);
  const { state } = reader;
  assert.deepEqual(state.downloads, ["phase-29-answers.json"]);
  assert.equal(state.blob.type, "application/json");
  assert.equal(state.revoked, "blob:result");
  const answers = data.jobs.map(({ id }, i) => ({
    id,
    opened: i % 4 < 2,
    decision: ["release", "hold", "ask"][i % 3],
    seconds: i === 7 ? 86400 : 3,
    clear: ["yes", "partly", "no"][i % 3],
    comment: i === 0 ? "a".repeat(500) : i === 1 ? "案内 📄" : "",
  }));
  assert.deepEqual(JSON.parse(await state.blob.text()), { version: 1, form: data.form, answers });
});

test("a blocked download leaves a local copy available", () => {
  const data = exercise();
  const reader = load(data, true);
  complete(reader, data);
  assert.deepEqual(reader.state.downloads, []);
  assert.equal(JSON.parse(reader.ui.copy.value).answers.length, 8);
  assert.ok(!reader.ui.fallback.hidden);
});

test("the real exercise round-trips through the private scorer", async () => {
  const { execFileSync } = await import("node:child_process");
  const { mkdtempSync, rmSync, writeFileSync } = await import("node:fs");
  const { join } = await import("node:path");
  const { tmpdir } = await import("node:os");
  const { fileURLToPath } = await import("node:url");
  const dir = mkdtempSync(join(tmpdir(), "simurgh-reader-"));
  const command = fileURLToPath(new URL("../pilot.py", import.meta.url));
  const run = (...args) =>
    execFileSync("python3.12", ["-ISB", command, ...args], { encoding: "utf8", timeout: 10000 });
  try {
    const page = join(dir, "reader.html"),
      file = join(dir, "answers.json");
    run("page", page);
    const data = JSON.parse(
      readFileSync(page, "utf8").match(
        /<script [^>]*type="application\/json"[^>]*>([\s\S]*?)<\/script>/
      )[1]
    );
    const reader = load(data);
    complete(reader, data);
    writeFileSync(file, await reader.state.blob.text(), { mode: 0o600, flag: "wx" });
    const result = JSON.parse(run("score", file));
    assert.equal(result.form, data.form);
    assert.equal(result.lookups, 4);
    assert.equal(result.reviews.length, 8);
    assert.equal(result.reviews.filter((r) => r.has_note).length, 2);
    assert.equal(result.ambiguity_flags, 5);
  } finally {
    rmSync(dir, { recursive: true, force: true });
  }
});
