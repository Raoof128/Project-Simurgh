// SPDX-License-Identifier: AGPL-3.0-or-later
// Guard: from Phase 27 on, every study plan answers each rule in docs/research/METR_ADOPTION.md,
// and its front page names the rules it does not meet. Also checks that the reading record behind
// the rules is whole: every finding points at a rule or says why it has none.
import assert from "node:assert/strict";
import { existsSync, readdirSync, readFileSync } from "node:fs";
import { join } from "node:path";
import { test } from "node:test";

const RESEARCH = "docs/research";
const RECORD = `${RESEARCH}/gap-hunt-metr-2026-12-26`;
const FIRST_PHASE = 27;
const STATUSES = ["Met", "Not met", "Not relevant"];

const read = (path) => readFileSync(path, "utf8");
const json = (name) => JSON.parse(read(`${RECORD}/${name}.json`));
const ruleIds = () =>
  [...read(`${RESEARCH}/METR_ADOPTION.md`).matchAll(/^### (MR-\d{2}) /gm)].map((m) => m[1]);

/** What is wrong with a plan's answers to the rules. An empty list means nothing is. */
function adoptionFaults(protocol, frontPage, ids) {
  const section = /^## METR requirements$([\s\S]*?)(?=^## |(?![\s\S]))/m.exec(protocol)?.[1];
  if (section === undefined) return ["no section called METR requirements"];
  const rows = [...section.matchAll(/^\|\s*(MR-\d{2})\s*\|([^|]*)\|([^|]*)\|\s*$/gm)].map((m) =>
    m.slice(1).map((cell) => cell.trim())
  );
  const faults = [];
  for (const id of ids) {
    const own = rows.filter((row) => row[0] === id);
    if (own.length !== 1) {
      faults.push(`${id} is answered ${own.length} times`);
      continue;
    }
    const [, status, reason] = own[0];
    if (!STATUSES.includes(status)) faults.push(`${id} has the status "${status}"`);
    if (reason.split(/\s+/).length < 4) faults.push(`${id} gives no reason`);
    if (status === "Not met" && frontPage !== null && !frontPage.includes(id))
      faults.push(`${id} is not met and the front page does not say so`);
  }
  for (const [id] of rows) if (!ids.includes(id)) faults.push(`${id} is not a rule`);
  return faults;
}

test("the rules are numbered from MR-01 without a gap", () => {
  const ids = ruleIds();
  assert.ok(ids.length > 0);
  assert.deepEqual(
    ids,
    ids.map((_, i) => `MR-${String(i + 1).padStart(2, "0")}`)
  );
});

test("every study from Phase 27 on answers every rule", () => {
  const ids = ruleIds();
  for (const folder of readdirSync(RESEARCH)) {
    const phase = Number(/(?:^|-)phase-(\d+)/.exec(folder)?.[1]);
    if (!(phase >= FIRST_PHASE)) continue;
    const plan = join(RESEARCH, folder, "PROTOCOL.md");
    const page = join(RESEARCH, folder, "README.md");
    assert.ok(existsSync(plan), `${folder} has no PROTOCOL.md`);
    assert.deepEqual(
      adoptionFaults(read(plan), existsSync(page) ? read(page) : null, ids),
      [],
      folder
    );
  }
});

test("the check refuses a plan that skips, blurs or hides a rule", () => {
  const ids = ["MR-01", "MR-02"];
  const plan = (...rows) => `# Plan\n\n## METR requirements\n\n${rows.join("\n")}\n\n## Next\n`;
  const one = "| MR-01 | Met | The outcome is a tool call |";
  const two = "| MR-02 | Not met | Only one kind of task exists |";
  assert.deepEqual(adoptionFaults(plan(one, two), "Not met: MR-02", ids), []);
  assert.deepEqual(adoptionFaults(plan(one, two), null, ids), []);
  for (const [text, page] of [
    ["# Plan\n", null],
    [plan(one), null],
    [plan(one, one, two), "MR-02"],
    [plan(one, two.replace("Not met", "Mostly")), "MR-02"],
    [plan(one, "| MR-02 | Met |  |"), null],
    [plan(one, two), "All rules are met."],
    [plan(one, two, "| MR-03 | Met | This rule does not exist |"), "MR-02"],
    [`# Plan\n\n## METR requirements\n\n${one}\n\n## Next\n\n${two}\n`, "MR-02"],
  ])
    assert.notDeepEqual(adoptionFaults(text, page, ids), [], text);
});

test("the steps of a study use every rule and no other", () => {
  const steps = /^## The steps of a study$([\s\S]*?)(?=^## )/m.exec(
    read(`${RESEARCH}/METR_ADOPTION.md`)
  )?.[1];
  assert.ok(steps, "no steps");
  const rows = [...steps.matchAll(/^\| (\d+) +\|/gm)].map((m) => Number(m[1]));
  assert.ok(rows.length > 0);
  assert.deepEqual(
    rows,
    rows.map((_, i) => i + 1)
  );
  assert.deepEqual([...new Set(steps.match(/MR-\d{2}/g))].sort(), ruleIds());
});

test("the template has every rule and cannot pass until it is filled in", () => {
  const ids = ruleIds();
  const blank = read(`${RESEARCH}/PROTOCOL_TEMPLATE.md`);
  assert.equal(
    adoptionFaults(blank, null, ids).filter((f) => f.includes("status")).length,
    ids.length
  );
  const filled = blank.replace(
    /^(\| MR-\d{2} \|)[^|]*\|[^|]*\|$/gm,
    "$1 Met | It is met in this part |"
  );
  assert.deepEqual(adoptionFaults(filled, null, ids), []);
});

test("the readable list holds every finding, method and idea once", () => {
  const page = read(`${RECORD}/BY_RULE.md`).replace(/\s+/g, " ");
  for (const [name, key] of [
    ["findings", "claim"],
    ["methods", "practice"],
    ["ideas", "question"],
  ])
    for (const item of json(name)) {
      assert.equal(page.split(`**${item.id}**`).length, 2, `${item.id} is not listed once`);
      assert.ok(
        page.includes(item[key].replace(/\s+/g, " ").trim()),
        `${item.id} reads differently`
      );
    }
});

test("no finding or method is lost", () => {
  const ids = ruleIds();
  const sources = new Set(json("sources").map((s) => s.id));
  const findings = json("findings");
  const methods = json("methods");
  const used = new Set();
  for (const item of [...findings, ...methods]) {
    assert.ok(sources.has(item.source), `${item.id} names a source that is not listed`);
    assert.ok(item.quote.split(/\s+/).length <= 48, `${item.id} quotes too much`);
    for (const rule of item.rules) {
      assert.ok(ids.includes(rule), `${item.id} points at ${rule}`);
      used.add(rule);
    }
    if (item.rules.length === 0) assert.ok(item.no_rule, `${item.id} has no rule and no reason`);
  }
  for (const list of [findings, methods, json("ideas")])
    assert.equal(new Set(list.map((item) => item.id)).size, list.length);
  assert.deepEqual(
    ids.filter((id) => !used.has(id)),
    [],
    "rules without a finding behind them"
  );
});

test("the counts on the page are the counts in the record", () => {
  const page = read(`${RESEARCH}/GAP_HUNT_METR_2026-12-26.md`);
  const findings = json("findings");
  const count = (effect) => findings.filter((f) => f.effect === effect).length;
  for (const line of [
    `| Findings | ${findings.length} |`,
    `| Methods worth copying | ${json("methods").length} |`,
    `| Study ideas | ${json("ideas").length} |`,
    `| Texts read | ${json("sources").length} |`,
    `| Supports Simurgh | ${count("supports")} |`,
    `| Weakens a claim or a design | ${count("weakens")} |`,
    `| Names a gap | ${count("new_gap")} |`,
    `| Offers a better method | ${count("better_method")} |`,
    `| Context | ${count("context")} |`,
    `| Came before a Simurgh result | ${count("predates")} |`,
  ])
    assert.ok(page.replace(/ +/g, " ").includes(line), `the page does not say: ${line}`);
  for (const f of findings.filter((f) => f.effect === "new_gap"))
    assert.match(page, new RegExp(`\\| ${f.gap} +\\|`), `${f.id} names ${f.gap}`);
});
