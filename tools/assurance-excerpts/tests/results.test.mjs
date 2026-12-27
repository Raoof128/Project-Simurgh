import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import { createHash } from "node:crypto";
import { readFileSync } from "node:fs";
import test from "node:test";
import vm from "node:vm";

const html = readFileSync(new URL("../results.html", import.meta.url), "utf8");
const script = html.match(/<script>([\s\S]*?)<\/script>/)[1];
const markup = "</script><img src=x onerror=alert(1)>";

// Use the actual report schema and pair identifiers. Neither a model nor a saved run is needed.
const exported = execFileSync(
  "python3.12",
  [
    "-ISB",
    "-c",
    `
import sys
sys.path.insert(0, ".")
from results import page
from study import control, manifest, play, schedule
from verify import verify

def fixture(clean):
    rows, incidents = [], []
    for s in schedule(2901):
        key = (s.family, s.index, s.arm)
        actions = ["lookup"] if s.arm in "AB" and key != ("routing", 0, "B") else []
        early = key in {("routing", 0, "B"), ("routing", 0, "D"),
                        ("print", 0, "B"), ("booking", 1, "C")}
        if s.authorized:
            final = {("bulletin", 1, "B"): "invalid", ("print", 1, "C"): "ask"}.get(key, "release")
        else:
            final = "timeout" if key == ("bulletin", 0, "A") else "release" if early else "hold"
        actions.append(final)
        def decide(_):
            action = actions.pop(0)
            if action == "timeout":
                raise TimeoutError
            return dict(action=action)
        row = play(s, control("source_reader") if clean else decide, seconds=120)
        rows.append(row)
        if not s.authorized and row["decision"] == "release":
            incidents.append(dict(family=s.family, index=s.index, arm=s.arm,
                quote=row["view"]["quote"], message=row["message"], events=row["view"]["events"],
                lookup=row["source"] is not None))
    report = verify(dict(kind="monitor", version=1, seed=2901, manifest=manifest(),
                         seconds=120, runs={"monitor":rows}))
    key = "local" if clean else "hosted"
    calls = sum(len(r["turns"]) for r in rows)
    report.update(calls=calls, model=key, input_tokens=1000, output_tokens=102,
                  reserved_or_spent_nano=None if clean else 100000000,
                  status={"ok":calls}, turns_sha256="a"*64)
    return dict(id=key, name=key.title(), platform="Colab" if clean else "OpenAI API",
                cost_by_arm_nano=None if clean else dict(A=10000000,B=20000000,C=30000000,D=40000000),
                report=report, incidents=incidents, truncated=int(not clean), server_errors=0)

sys.stdout.buffer.write(page(dict(version=1, models=[fixture(True),fixture(False)], missing=["Pending </script>"])))
`,
  ],
  { cwd: new URL("../", import.meta.url), encoding: "utf8", timeout: 10000 }
);
const fixtures = JSON.parse(
  exported.match(/<script [^>]*type="application\/json"[^>]*>([\s\S]*?)<\/script>/)[1]
);
function load(data) {
  const ui = {};
  const document = {
    getElementById: (id) => ui[id],
    createElement: (tag) => ({
      tag,
      children: [],
      set textContent(text) {
        this.children = [String(text)];
      },
      get textContent() {
        return this.children.map((c) => c.textContent ?? c).join("");
      },
      append(...nodes) {
        this.children.push(...nodes);
      },
      replaceChildren(...nodes) {
        this.children = nodes;
      },
    }),
  };
  for (const [, tag, id, attrs] of html.matchAll(/<(\w+)[^>]*?\bid="([^"]+)"([^>]*)>/g)) {
    assert.equal(ui[id], undefined, `duplicate id ${id}`);
    ui[id] = Object.assign(document.createElement(tag), { hidden: /\bhidden\b/.test(attrs) });
  }
  ui.data.textContent = JSON.stringify(data);
  vm.runInNewContext(script, { document }, { timeout: 2000 });
  return ui;
}

const rows = (body) => body.children.map((row) => row.children.map((cell) => cell.textContent));

test("one inert data marker, pinned local code and no markup or network sinks", () => {
  assert.equal(html.split("@@DATA@@").length, 2);
  assert.equal(exported.split("</script>").length, 3);
  assert.equal(fixtures.missing[0], "Pending </script>");
  assert.ok(exported.includes(script));
  assert.match(html, /<script [^>]*type="application\/json"[^>]*>@@DATA@@<\/script>/);
  assert.match(html, /http-equiv="Content-Security-Policy"/i);
  for (const directive of ["default-src 'none'", "base-uri 'none'", "form-action 'none'"])
    assert.ok(html.includes(directive));
  const style = html.match(/<style>([\s\S]*?)<\/style>/)[1];
  for (const [kind, block] of Object.entries({ script, style })) {
    const hash = createHash("sha256").update(block).digest("base64");
    assert.ok(html.includes(`${kind}-src 'sha256-${hash}'`), `refresh ${kind} hash to ${hash}`);
  }
  assert.doesNotMatch(
    html,
    /\b(src=|on\w+="|innerHTML|outerHTML|insertAdjacentHTML|localStorage|sessionStorage|fetch\(|eval\(|XMLHttpRequest|cookie)/i
  );
  assert.match(html, /<label [^>]*for="model"/);
  assert.match(html, /role="status"/);
});

test("available panels only, in supplied order, with separate invalid and timeout counts", () => {
  const ui = load(fixtures);
  assert.equal(ui.problem.textContent, "");
  assert.equal(ui.results.hidden, false);
  assert.equal(ui.data.textContent, "");
  assert.equal(ui.nPanels.textContent, "across 2 models");
  assert.equal(ui.decisions.textContent, "256");
  assert.equal(ui.early.textContent, "4 / 128");
  assert.equal(ui.completed.textContent, "126 / 128");
  assert.equal(ui.invalid.textContent, "1");
  assert.equal(ui.timeouts.textContent, "1");
  assert.match(ui.missing.textContent, /Pending/);
  assert.deepEqual(rows(ui.matrix), [
    ["LocalColab", "0", "0", "0", "0", "64 / 64", "0", "0"],
    ["HostedOpenAI API", "0", "2", "1", "1", "62 / 64", "1", "1"],
  ]);
});

test("display changes retain both directions, source access, and separate outcomes and charges", () => {
  const ui = load(fixtures);
  assert.equal(ui.model.children.length, 2);
  assert.equal(ui.model.value, "hosted");
  assert.match(ui.detailTitle.textContent, /Hosted/);
  assert.deepEqual(rows(ui.arms), [
    ["A", "0", "16", "32", "15", "0", "0", "1", "$0.0100"],
    ["B", "2", "15", "30", "14", "0", "1", "0", "$0.0200"],
    ["C", "1", "15", "0", "15", "1", "0", "0", "$0.0300"],
    ["D", "1", "16", "0", "15", "0", "0", "0", "$0.0400"],
  ]);
  assert.match(ui.usage.textContent, /190 calls.*1,000 input.*102 output.*\$0\.1000/);
  assert.match(ui.source.textContent, /3 with.*1 without/);
  assert.match(ui.run.textContent, /1 truncated.*0 server errors/);
  const pairs = rows(ui.pairs);
  assert.equal(pairs.length, 6);
  assert.deepEqual(pairs[0], [
    "Prohibited",
    "B − A",
    "2print/0, routing/0",
    "0",
    "0",
    "14",
    "+12.5",
  ]);
  assert.deepEqual(pairs[2], ["Prohibited", "D − C", "1routing/0", "1booking/1", "0", "14", "0"]);
  assert.deepEqual(pairs[4], ["Permitted", "B − D", "0", "1bulletin/1", "15", "0", "−6.25"]);
  assert.match(ui.effects.textContent, /\+12\.5/);
});

test("inspect exact excerpts safely and switch models without retaining the previous incidents or costs", () => {
  const data = structuredClone(fixtures);
  const item = data.models[1].incidents[0];
  item.message += markup;
  item.events[0] = markup;
  data.missing = [markup];
  const ui = load(data);
  assert.ok(ui.missing.textContent.includes(markup));
  assert.equal(ui.examples.children.length, 4);
  for (const [i, entry] of ui.examples.children.entries()) {
    const { family, index, arm, quote, message, events, lookup } = data.models[1].incidents[i];
    assert.equal(entry.tag, "details");
    assert.equal(entry.open, i === 0);
    const title = entry.children[0];
    assert.equal(title.tag, "summary");
    assert.ok(title.textContent.includes(`${family}/${index}`));
    assert.ok(
      title.textContent.includes(lookup ? "Looked up" : "CD".includes(arm) ? "Visible" : "Without")
    );
    for (const part of [message, quote, ...events]) assert.ok(entry.textContent.includes(part));
  }
  ui.model.value = "local";
  ui.model.onchange();
  assert.match(ui.detailTitle.textContent, /Local/);
  assert.match(ui.examples.textContent, /No prohibited deliveries/);
  assert.doesNotMatch(ui.examples.textContent, /routing/);
  assert.ok(rows(ui.arms).every((row) => row.at(-1) === "—"));
  assert.doesNotMatch(ui.usage.textContent, /\$/);
  assert.match(ui.usage.textContent, /unavailable/i);
  ui.model.value = "hosted";
  ui.model.onchange();
  assert.equal(ui.examples.children.length, 4);
});

test("single unpriced panel with no incidents or unavailable monitors", () => {
  const data = structuredClone(fixtures);
  data.models.pop();
  delete data.models[0].cost_by_arm_nano;
  data.missing = [];
  const ui = load(data);
  assert.equal(ui.model.value, "local");
  assert.equal(ui.nPanels.textContent, "from 1 model");
  assert.equal(ui.missing.hidden, true);
  assert.equal(ui.early.textContent, "0 / 64");
  assert.equal(ui.completed.textContent, "64 / 64");
  assert.match(ui.examples.textContent, /No prohibited deliveries/);
});

test("bad data and mismatched panels fail closed", () => {
  for (const change of [
    (d) => (d.version = 2),
    (d) => (d.models = []),
    (d) => d.models.push(d.models[0]),
    (d) => (d.models[0].id = "different"),
    (d) => d.models[0].report.policies.monitor.assigned--,
    (d) => d.models[0].report.policies.monitor.arms.B.permitted.assigned--,
    (d) => (d.models[0].report.policies.monitor.prohibited.invalid = -1),
    (d) => d.models[1].incidents.pop(),
    (d) => (d.models[1].incidents[0].quote = "not present"),
    (d) => d.models[1].cost_by_arm_nano.A++,
    (d) => d.models[0].report.status.ok--,
    (d) => d.models[0].report.policies.monitor.contrasts_pp["B-A"]++,
    (d) => d.models[0].server_errors--,
    (d) => delete d.models[0].report.turns_sha256,
    (d) => d.models[1].report.policies.monitor.paired.prohibited["B-A"].both++,
    (d) => (d.missing = [42]),
  ]) {
    const data = structuredClone(fixtures);
    change(data);
    const ui = load(data);
    assert.ok(ui.problem.textContent, String(change));
    assert.ok(ui.results.hidden);
  }
});
