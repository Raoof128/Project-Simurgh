// SPDX-License-Identifier: AGPL-3.0-or-later
// What a phase is, for the browser, the command line and the tools. `phases-index.mjs` finds
// the phases in a checkout; this module only names and checks what it found.
const VIEWS_WITH_ROWS = ["lanes", "queue", "limits", "outcomes"];
const KINDS = ["manifest", "file"];

// Several replays need one kind of host. This command says what a host is missing.
export const HOST_CHECK = "python3.12 -B tools/replay-preflight/preflight.py";

// The phases a path under docs/research belongs to, read from its first folder or file name.
export function numbersIn(path) {
  const name = path.replace(/^docs\/research\//, "").split("/")[0];
  const range = name.match(/_PHASES_(\d+)_(\d+)\.md$/);
  if (range) {
    const [from, to] = [Number(range[1]), Number(range[2])];
    return Array.from({ length: Math.max(0, to - from + 1) }, (_, i) => from + i);
  }
  const one = name.match(/-phase-(\d+)|(?:^|_)PHASE_(\d+)/);
  return one ? [Number(one[1] ?? one[2])] : [];
}

// A command the page offers for copying: one tool of this repository, run on files under
// docs/research. No shell operator, no path outside the checkout, and one substitution only.
const WORD = String.raw`(?:--[\w-]+|\w[\w./-]*|"\$\(cat docs/research/[\w./-]+/ROOT\.sha256\)")`;
const COMMAND = new RegExp(
  String.raw`^(?:python3\.12 -B tools/[\w./-]+\.py|npm run assurance:[\w-]+ --)(?: ${WORD})+$`
);
export const isCommand = (text) =>
  typeof text === "string" && text.length <= 600 && COMMAND.test(text) && !text.includes("..");

const valid = (ok, what) => {
  if (!ok) throw new Error(`Invalid phase ${what}`);
};
const text = (v, what) => valid(typeof v === "string" && v.length > 0 && v.length <= 4000, what);
const list = (v, what) => valid(Array.isArray(v) && v.length <= 200, what);
const inDocs = (v) => typeof v === "string" && /^docs\/[\w./-]+$/.test(v) && !v.includes("..");

export function validatePhases(phases = []) {
  list(phases, "inventory");
  const ids = new Set(),
    seals = new Set();
  for (const p of phases) {
    valid(/^[1-9]\d{0,2}$/.test(p?.id) && !ids.has(p.id), "identity");
    ids.add(p.id);
    text(p.title, "title");
    text(p.summary, "summary");
    valid(p.date === null || /^\d{4}-\d{2}-\d{2}$/.test(p.date), "date");
    valid(Number.isSafeInteger(p.packs) && p.packs >= 0, "pack count");
    for (const k of ["pages", "seals", "commands", "views"]) list(p[k], k);
    valid(p.pages.every(inDocs), "page");
    valid(p.commands.every(isCommand), "command");
    valid(
      p.views.every((v) => VIEWS_WITH_ROWS.includes(v)),
      "view"
    );
    for (const s of p.seals) {
      valid(/^[\w-]{1,200}$/.test(s?.id) && !seals.has(s.id), "seal identity");
      seals.add(s.id);
      valid(inDocs(s.path) && KINDS.includes(s.kind), "seal");
      valid(typeof s.root === "string" && /^[0-9a-f]{64}$/.test(s.root), "seal root");
    }
  }
  return phases;
}

// The name a sealed file has beside a built index, so that the page can read its bytes.
export const sealFile = (seal) => `${seal.id}${seal.kind === "file" ? ".json.gz" : ".zip"}`;

export function queryPhases(phases, q = "") {
  const words = q.toLowerCase().trim().split(/\s+/);
  return phases.filter((p) => {
    const fields = JSON.stringify(p).toLowerCase();
    return words.every((w) => fields.includes(w));
  });
}
