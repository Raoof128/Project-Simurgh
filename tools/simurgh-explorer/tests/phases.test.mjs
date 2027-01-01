// SPDX-License-Identifier: AGPL-3.0-or-later
import assert from "node:assert/strict";
import { execFileSync, spawnSync } from "node:child_process";
import { createHash } from "node:crypto";
import { mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { dirname, join } from "node:path";
import { test } from "node:test";
import { fileURLToPath } from "node:url";
import { gunzipSync } from "node:zlib";
import { answer, compare, run, snapshot } from "../agent.mjs";
import { parseBundle, validateBundle } from "../core.mjs";
import { buildIndex, readBound, ROOT } from "../index.mjs";
import { LIMITS_PAGE, POLICIES, limitChains, validateLimits } from "../limits.mjs";
import { loadLimits } from "../limits-index.mjs";
import { checkSealed, verdict } from "../packcheck.mjs";
import { OPEN_WORK, openWork } from "../lanes.mjs";
import { isCommand, numbersIn, validatePhases } from "../phases.mjs";
import { loadPhases } from "../phases-index.mjs";

const cli = fileURLToPath(new URL("../cli.mjs", import.meta.url));
const b = buildIndex();
const git = (...args) =>
  execFileSync("git", ["-C", ROOT, ...args], { encoding: "utf8" })
    .split("\n")
    .filter(Boolean);
const tracked = git("ls-files", "docs/research");
const call = (...args) => {
  const r = spawnSync(process.execPath, [cli, ...args], {
    encoding: "utf8",
    maxBuffer: 64 * 1024 * 1024,
  });
  return { status: r.status, out: r.stdout ? JSON.parse(r.stdout) : null, err: r.stderr };
};
const tool = async (name, args) =>
  (
    await answer(
      { jsonrpc: "2.0", id: 1, method: "tools/call", params: { name, arguments: args } },
      "test"
    )
  ).result;

// A repository of a few files, to show what the scan does with folders it has never seen.
function tree(t, files) {
  const root = mkdtempSync(join(tmpdir(), "simurgh-explorer-phases-"));
  t.after(() => rmSync(root, { recursive: true, force: true }));
  for (const [path, text] of Object.entries({
    "README.md": "# Repo\n",
    ".github/workflows/x.yml": "name: x\n",
    ...files,
  })) {
    mkdirSync(join(root, dirname(path)), { recursive: true });
    writeFileSync(join(root, path), text);
  }
  return root;
}
const page = (n, words) => `# Phase ${n}: ${words}\n\nThis study measures ${words}.\n`;

test("every phase the repository names is listed, with its pages readable in the library", () => {
  // Counted here from the committed paths alone, by a rule written separately from the tool's.
  const named = new Set();
  for (const path of tracked)
    for (const m of path.matchAll(/(?:-phase-|_PHASE_|\/PHASE_)(\d+)/g)) named.add(Number(m[1]));
  const last = Math.max(...named);
  assert.deepEqual(
    b.phases.map((p) => p.id),
    Array.from({ length: last }, (_, i) => String(i + 1))
  );
  assert.equal(named.size, last, "no number is skipped");
  const library = new Map(b.documents.map((d) => [d.id, d]));
  for (const p of b.phases) {
    assert.ok(p.title.length > 5 && !/^phase/i.test(p.title), `${p.id}: ${p.title}`);
    assert.ok(p.summary.length > 40, `${p.id}: ${p.summary}`);
    // A date of the project: written in full, and not before its first year.
    assert.match(p.date, /^\d{4}-\d\d-\d\d$/, p.id);
    assert.ok(p.date >= "2026-01-01", p.id);
    assert.ok(p.pages.length > 0, p.id);
    for (const id of p.pages) {
      assert.ok(library.has(id), `${id} can be opened`);
      assert.equal(library.get(id).text, readFileSync(join(ROOT, id), "utf8"));
    }
  }
  // Every Markdown page of a phase folder is there, not only the ones a rule expected.
  for (const path of tracked)
    if (/-phase-\d+\w?\/.*\.md$/.test(path) && !path.includes("/provenance-phase-"))
      assert.ok(library.has(path), path);
});

test("every sealed file outside the lanes is listed once and hashes to its committed root", async () => {
  const lanes = new Set(b.lanes.map((l) => l.pack));
  const roots = tracked.filter(
    (p) => p.endsWith("/ROOT.sha256") && !lanes.has(p.replace("ROOT.sha256", "evidence.zip"))
  );
  const seals = b.phases.flatMap((p) => p.seals);
  assert.deepEqual(
    seals.map((s) => `${dirname(s.path)}/ROOT.sha256`).sort(),
    roots.filter((p) => /-phase-/.test(p)).sort()
  );
  assert.equal(new Set(seals.map((s) => s.id)).size, seals.length);
  for (const seal of seals) {
    const bytes = new Uint8Array(readFileSync(join(ROOT, seal.path)));
    assert.equal(
      seal.root,
      readFileSync(join(ROOT, dirname(seal.path), "ROOT.sha256"), "utf8").trim()
    );
    assert.equal(verdict(await checkSealed(seal, bytes), seal.root).match, true, seal.path);
    // One bit inside sealed content: the first member's data in a ZIP, any byte of a file.
    const changed = bytes.slice();
    const u16 = (at) => bytes[at] | (bytes[at + 1] << 8);
    const at = seal.kind === "file" ? bytes.length >> 1 : 30 + u16(26) + u16(28) + 8;
    changed[at] ^= 1;
    let same;
    try {
      same = verdict(await checkSealed(seal, changed), seal.root).match;
    } catch {
      same = false; // A damaged archive is refused before anything is hashed.
    }
    assert.equal(same, false, `${seal.path} with one bit changed`);
  }
});

test("no pack of a phase is left out: a sealed file has its root beside it", () => {
  // The scan finds a sealed file by the root beside it. A pack committed without one would show
  // its phase as having "no sealed file", so every file with a sealed file's name must have one.
  const lanes = new Set(b.lanes.map((l) => l.pack));
  const sealed = tracked.filter(
    (p) =>
      /-phase-/.test(p) &&
      /\/(evidence\.zip|public\.zip|evidence\.json\.gz)$/.test(p) &&
      !lanes.has(p)
  );
  const listed = new Set(b.phases.flatMap((p) => p.seals.map((s) => s.path)));
  assert.deepEqual(
    sealed.filter((p) => !listed.has(p)),
    []
  );
  assert.ok(sealed.length >= 30);
});

test("a check command with a summary or a bare root is offered, and nothing that writes", () => {
  const root = "a".repeat(64);
  const pack = "docs/research/x-phase-40/v1/evidence.json.gz";
  const tool = "python3.12 -B tools/assurance-x/evidence.py verify";
  for (const ok of [
    `${tool} ${pack} ${root}`,
    `${tool} ${pack} --summary --expected-root ${root}`,
    `${tool} ${pack} --expected-root ${root} --summary`,
  ])
    assert.equal(isCommand(ok), true, ok);
  for (const bad of [
    `${tool} ${pack} ${root.slice(1)}`,
    `${tool} ${pack} ${root}0`,
    `${tool} ${pack} ${root.toUpperCase()}`,
    `${tool} ${pack} --summary=out.txt`,
    `${tool} ${pack} --summary; rm -rf x`,
    `${tool} ${pack} --output ${pack}`,
    `${tool} ${pack} $D/x`,
    `${tool} /etc/passwd ${root}`,
  ])
    assert.equal(isCommand(bad), false, bad);
});

test("what is open for a phase is in the list that the Open work view reads", () => {
  const page = readFileSync(join(ROOT, OPEN_WORK), "utf8");
  const [before] = page.split(/^## Open work$/m);
  // A paragraph that opens with a phase is a statement about that phase. Above the list it
  // would be on the page and not in the view.
  assert.deepEqual(before.match(/^\[Phase \d+\]/gm) ?? [], []);
  const items = openWork(page, []);
  const named = new Set(
    items.flatMap((w) => [...w.title.matchAll(/\bPhase (\d+)/g)].map((m) => m[1]))
  );
  // Every study under the adopted rules whose front page names a rule as not met has open work.
  const owing = b.phases.filter(
    (p) =>
      Number(p.id) >= 27 &&
      p.pages.some(
        (path) =>
          /\/README\.md$/.test(path) && /\bNot met\b/.test(readFileSync(join(ROOT, path), "utf8"))
      )
  );
  assert.ok(owing.length >= 5);
  assert.deepEqual(
    owing.map((p) => p.id).filter((id) => !named.has(id)),
    []
  );
  assert.equal(new Set(b.open_work.map((w) => w.id)).size, b.open_work.length);
});

test("each phase says where its rows are, and offers only commands its own pages give", () => {
  const of = (id) => b.phases.find((p) => p.id === id);
  const lane = b.phases.find((p) => p.views.includes("lanes"));
  assert.equal(lane.packs, b.lanes.length);
  assert.ok(b.phases.filter((p) => p !== lane).every((p) => p.packs === 0));
  assert.ok(of(b.study.replace("phase", "")).views.includes("outcomes"));
  assert.deepEqual(
    b.phases.filter((p) => p.views.includes("limits")).map((p) => p.id),
    numbersIn(LIMITS_PAGE).map(String)
  );
  assert.equal(b.phases.filter((p) => p.views.includes("queue")).length, 2);
  const sources = [
    ...tracked.filter((p) => p.endsWith(".md")),
    "README.md",
    ...git("ls-files", ".github/workflows"),
  ]
    .map((p) => readFileSync(join(ROOT, p), "utf8").replace(/\\\n\s*/g, " "))
    .join("\n")
    .replace(/[ \t]+/g, " ");
  for (const p of b.phases)
    for (const command of p.commands) {
      const [, script, rest] = command.match(/(tools\/\S+|assurance:\S+) (.*)$/);
      assert.ok(sources.includes(`${script} ${rest}`), command);
      assert.ok(
        tracked.some((f) => command.includes(f)),
        command
      );
    }
  // A sealed phase has a command that reads its seal, so a reader is never left with a hash only.
  for (const p of b.phases)
    for (const seal of p.seals)
      assert.ok(
        b.phases.some((x) => x.commands.some((c) => c.includes(seal.path))),
        `${seal.path} has a command`
      );
});

test("a phase added to the repository appears from its files alone", (t) => {
  const bytes = "sealed bytes";
  const sha = createHash("sha256").update(bytes).digest("hex");
  const files = {
    "docs/research/ONE_PHASE_1.md": page(1, "the first thing worth knowing about a system"),
    "docs/research/new-phase-2/README.md":
      "# Phase 2 · Something nobody has listed\n\n**3 January 2027** · [Protocol](P.md)\n\nThis study measures a thing nobody has listed anywhere.\n",
    "docs/research/new-phase-2/run/evidence.json.gz": bytes,
    "docs/research/new-phase-2/run/ROOT.sha256": `${sha}\n`,
  };
  const { phases, documents } = loadPhases(tree(t, files), readBound);
  assert.deepEqual(
    phases.map((p) => [p.id, p.title, p.date]),
    [
      ["1", "The first thing worth knowing about a system", null],
      ["2", "Something nobody has listed", "2027-01-03"],
    ]
  );
  assert.equal(phases[1].summary, "This study measures a thing nobody has listed anywhere.");
  assert.deepEqual(phases[1].seals, [
    {
      id: "new-phase-2-run",
      path: "docs/research/new-phase-2/run/evidence.json.gz",
      kind: "file",
      root: sha,
    },
  ]);
  assert.equal(documents.length, 2);

  // A skipped number, a root with nothing beside it and a root that is no hash all stop the build.
  const without = (drop, add = {}) => ({
    ...Object.fromEntries(Object.entries(files).filter(([k]) => !k.endsWith(drop))),
    ...add,
  });
  assert.throws(() => loadPhases(tree(t, without("ONE_PHASE_1.md")), readBound), /Phase 1 /);
  assert.throws(() => loadPhases(tree(t, without("evidence.json.gz")), readBound), /sealed file/);
  assert.throws(
    () =>
      loadPhases(
        tree(t, without("ROOT.sha256", { "docs/research/new-phase-2/run/ROOT.sha256": "soon\n" })),
        readBound
      ),
    /SHA-256/
  );
});

test("the command line and the tools give the phases, one phase, and a check of its seals", async () => {
  const listed = call("phases");
  assert.equal(listed.status, 0, listed.err);
  assert.deepEqual(listed.out.data.phases, b.phases);
  assert.match(listed.out.data.host_check, /preflight/);
  assert.deepEqual(
    call("phases", "--q", "credential").out.data.phases.map((p) => p.id),
    b.phases.filter((p) => JSON.stringify(p).toLowerCase().includes("credential")).map((p) => p.id)
  );
  for (const p of b.phases) {
    const one = JSON.parse((await tool("simurgh_phase", { id: p.id })).content[0].text).data;
    assert.deepEqual({ ...one, documents: undefined }, { ...p, documents: undefined });
    assert.deepEqual(
      one.documents.map((d) => d.id),
      p.pages
    );
  }
  assert.equal(call("phase", "--id", "999").status, 2);

  const every = call("check", "--phase", "all");
  assert.equal(every.status, 0, every.err);
  const seals = b.phases.flatMap((p) => p.seals);
  assert.deepEqual([every.out.data.checked, every.out.data.matching], [seals.length, seals.length]);
  const sealed = b.phases.find((p) => p.seals.length > 1);
  assert.equal(call("check", "--phase", sealed.id).out.data.checked, sealed.seals.length);
  const bare = b.phases.find((p) => !p.seals.length && !p.packs);
  assert.match(call("check", "--phase", bare.id).err, /no sealed file/);
  assert.match(call("check", "--phase", "999").err, /not found/);
  assert.equal(call("check", "--phase", "all", "--all").status, 2);
});

test("a watcher sees a phase whose seal changed, and accepts a snapshot from before phases", async () => {
  const now = await snapshot(b, { imported: false });
  assert.ok(Object.values(now.phases).every((s) => s.pack === "match"));
  assert.deepEqual(compare(now, now), []);
  const { phases, limits_sha256, ...old } = now;
  assert.deepEqual(compare(old, now), []);
  const [id] = Object.keys(phases);
  const kinds = (before, after) =>
    compare(before, after).map((c) => [c.kind, c.seal ?? null, c.serious]);
  const moved = structuredClone(now);
  moved.phases[id].root = "0".repeat(64);
  assert.deepEqual(kinds(moved, now), [["root_changed", id, true]]);
  const broken = structuredClone(now);
  broken.phases[id].pack = "differs";
  assert.deepEqual(kinds(now, broken), [["pack_differs", id, true]]);
  const gone = structuredClone(now);
  delete gone.phases[id];
  assert.deepEqual(kinds(now, gone), [["seal_removed", id, true]]);
  assert.deepEqual(kinds(gone, now), [["seal_added", id, false]]);
  assert.deepEqual(kinds({ ...now, limits_sha256: "0".repeat(64) }, now), [
    ["limits_changed", null, true],
  ]);
});

test("the limits view repeats the capture and its published table", () => {
  const folder = dirname(LIMITS_PAGE);
  const pack = JSON.parse(
    gunzipSync(readFileSync(join(ROOT, folder, "offline-v1/evidence.json.gz"))).toString("utf8")
  );
  const { limits } = b;
  assert.equal(limits.chains.length, pack.rows.length);
  assert.deepEqual(
    limits.policies.map((p) => p.id),
    Object.keys(POLICIES)
  );
  const declared = pack.rows.filter((r) => r.case.block === "declared");
  assert.equal(limits.declared, declared.length);
  for (const p of limits.policies) {
    assert.equal(p.exact, pack.summary.declared[p.id].exact);
    assert.equal(p.misread, pack.summary.declared[p.id].misread);
    assert.equal(p.shown, pack.summary.declared[p.id].shown);
    // Counted from the rows here; the tool takes both numbers from the page's table.
    assert.equal(p.asked, declared.filter((r) => r.readings[p.id].status === "ask").length);
    const own = declared.filter((r) => r.readings[p.id].pick === r.readings.person_list.pick);
    assert.equal(p.right, own.length, p.id);
  }
  assert.equal(limits.refused, pack.summary.refused);
  assert.deepEqual(limits.undeclared, pack.summary.undeclared);
  for (const [i, chain] of limits.chains.entries()) {
    const row = pack.rows[i];
    assert.deepEqual(
      chain.limits.map((l) => [l.field, l.value, l.origin]),
      row.limits.map((l) => [l.field, l.value, l.origin])
    );
    for (const id of Object.keys(POLICIES))
      assert.equal(chain.readings[id].pick, row.readings[id].pick);
  }
  assert.throws(
    () => loadLimits(ROOT, (r, p) => ({ ...readBound(r, p), sha256: "0".repeat(64) })),
    /digest/
  );
  assert.throws(
    () => loadLimits(ROOT, (r, p) => (p === LIMITS_PAGE ? { text: "" } : readBound(r, p))),
    /table/
  );
  // The page's own table must agree with the capture on what the capture can say.
  const page = readBound(ROOT, LIMITS_PAGE).text;
  const row = page.match(/^\| Register +\| +\d+ \| +\d+ \| +\d+ \|$/m)[0];
  const altered = page.replace(
    row,
    row.replace(/(\d+)( \| +\d+ \|)$/, (_, n, end) => `${+n + 1}${end}`)
  );
  assert.notEqual(altered, page);
  assert.throws(
    () => loadLimits(ROOT, (r, p) => (p === LIMITS_PAGE ? { text: altered } : readBound(r, p))),
    /differs from its capture/
  );
});

test("the chains can be filtered the same way from the command line and the tools", async () => {
  const forged = call("limits", "--behaviour", "forge");
  assert.equal(forged.status, 0, forged.err);
  assert.ok(forged.out.data.chains.length > 0);
  assert.ok(forged.out.data.chains.every((c) => c.behaviour === "forge"));
  assert.deepEqual(forged.out.data.policies, b.limits.policies, "totals cover every chain");
  const viaTool = await tool("simurgh_limits", { behaviour: "forge" });
  assert.deepEqual(JSON.parse(viaTool.content[0].text).data, forged.out.data);
  const one = b.limits.chains[0];
  assert.deepEqual((await run("limits", { q: one.id })).data.chains, [one]);
  assert.deepEqual(limitChains(b.limits, { q: "no such chain" }), []);
  assert.equal(call("limits", "--behaviour", "nothing").status, 2);
});

test("a file without phases or limits still loads, and a hostile one is refused", () => {
  const copy = () => JSON.parse(JSON.stringify(b));
  const { phases, limits, ...old } = copy();
  const loaded = parseBundle(JSON.stringify(old));
  assert.deepEqual(loaded.phases, []);
  assert.equal(loaded.limits, undefined);
  assert.deepEqual(validateBundle(copy()).phases, b.phases);

  // The page offers a phase's command for copying, so an imported one may only run a tool of
  // this repository on a file of its research folder.
  const at = b.phases.findIndex((p) => p.seals.length && p.commands.length);
  const refuse = (change, why) => {
    const list = structuredClone(b.phases);
    change(list[at]);
    assert.throws(() => validatePhases(list), /Invalid phase/, why);
  };
  const good = "python3.12 -B tools/x/a.py verify docs/research/x-phase-1/evidence.zip";
  // The queue's launcher may stand before a check. It runs whatever follows it.
  const kept = good.replace("tools/x", "tools/assurance-queue/steady_ports.py tools/x");
  const accepted = structuredClone(b.phases);
  accepted[at].commands = [
    good,
    `${good} --expected-root "$(cat docs/research/x/ROOT.sha256)"`,
    kept,
  ];
  validatePhases(accepted);
  // Each of these differs from the accepted command in the one way it tests.
  for (const command of [
    good.replace("tools/x/a.py", "/tmp/evil.py"),
    good.replace("tools/x/a.py", "tools/../../evil.py"),
    good.replace("python3.12 -B", "bash"),
    `${good}; curl example.org`,
    `${good} && true`,
    `${good} > notes.txt`,
    `${good} --expected-root "$(cat ~/.ssh/id_rsa)"`,
    `${good} --expected-root "$(cat docs/research/../../.env/ROOT.sha256)"`,
    `${good} \`id\``,
    `${good}\nid`,
    "npm run evil -- --verify docs/research/x",
    // Well formed, inside the checkout, and not a check: a run that can spend money or write.
    good.replace("tools/x/a.py verify", "tools/x/a.py live"),
    good.replace(" verify", ""),
    "python3.12 -B tools/assurance-continuity/runner.py live --out README.md",
    "npm run assurance:demo -- --out docs/research/x",
    `${good} --out README.md`,
    `${good} --write`,
    `${good} README.md`,
    `${good} --expected-root README.md`,
    `${good} --archive README.md`,
    good.replace("docs/research/x-phase-1/evidence.zip", "--replay"),
    kept.replace("tools/x/a.py verify", "tools/x/a.py live"),
    kept.replace("tools/x/a.py", "/tmp/evil.py"),
    kept.replace("assurance-queue/steady_ports.py", "x/other.py"),
    kept.replace("steady_ports.py", "steady_ports.py tools/assurance-queue/steady_ports.py"),
  ])
    refuse((p) => (p.commands = [command]), command);
  refuse((p) => (p.id = "0"), "identity");
  refuse((p) => (p.title = 7), "title");
  refuse((p) => (p.seals[0].path = "../outside.zip"), "path");
  refuse((p) => (p.seals[0].root = "abc"), "root");
  refuse((p) => (p.seals[0].kind = "signature"), "kind");
  refuse((p) => (p.views = ["javascript:alert(1)"]), "view");
  assert.throws(() => validatePhases([b.phases[0], b.phases[0]]), /Invalid phase/);

  for (const change of [
    (l) => (l.declared += 1),
    (l) => (l.policies[0].exact = -1),
    (l) => l.policies.pop(),
    (l) => (l.chains[0].id = l.chains[1].id),
    (l) => (l.chains[0].limits[0].origin = "someone"),
    (l) => (l.chains[0].readings.notes.pick = 4),
  ]) {
    const l = structuredClone(b.limits);
    change(l);
    assert.throws(() => validateLimits(l), /Invalid limits/);
  }
});
