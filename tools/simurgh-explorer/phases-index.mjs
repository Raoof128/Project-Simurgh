// SPDX-License-Identifier: AGPL-3.0-or-later
// Every phase of the project, found by listing docs/research. No phase is typed in: a new
// folder or page appears here once it exists, and a skipped number stops the build.
import { readdirSync } from "node:fs";
import { resolve } from "node:path";
import { plain } from "./lanes.mjs";
import { isCommand, numbersIn } from "./phases.mjs";

const RESEARCH = "docs/research";
const WORKFLOWS = ".github/workflows";
const SEALED = ["evidence.zip", "public.zip", "evidence.json.gz"];
const MONTHS =
  "January February March April May June July August September October November December".split(
    " "
  );
const DATE = new RegExp(`\\b(\\d{1,2}) (${MONTHS.join("|")}) (\\d{4})\\b`);
const requireThat = (ok, message) => {
  if (!ok) throw new Error(message);
};
const pad = (n) => String(n).padStart(2, "0");
const heading = (text) => text.match(/^#\s+(.+)/m)?.[1].trim() ?? null;
const capital = (text) => text.charAt(0).toUpperCase() + text.slice(1);

function firstDate(text) {
  const m = text.match(DATE);
  return m ? `${m[3]}-${pad(MONTHS.indexOf(m[2]) + 1)}-${pad(m[1])}` : null;
}

// "Phase 9: composed controls", "Phase 5 results: ..." and "Phase 21 · ..." all name a subject.
const subject = (title) =>
  title?.match(/^(?:\w+ )?phases? \d+\w?(?:[–-]\d+)?(?: \w+)*\s*[:·—]\s*(.+)$/i)?.[1] ?? null;

// The first paragraph that says something about the phase. A line of links, a date and a
// declaration of who approved what are not that.
export function phaseSummary(markdown) {
  const paragraphs = markdown
    .replace(/^(```|~~~)[\s\S]*?^\1[^\n]*$/gm, "")
    .split(/\n\s*\n/)
    .map((p) => p.trim())
    .filter((p) => p && !/^(#|\||>|[-*] |\d+\. |!\[|<)/.test(p) && !p.includes(" · "));
  for (const p of paragraphs) {
    const text = plain(p)
      .replace(/^(?:Recorded |Declared )?\d{1,2} \w+ \d{4}[^.]*\.\s*/, "")
      .replace(/[:;,]$/, ".");
    if (text.length > 40 && !/^(Status|Declared|Authority|Scope approved|Plan dated)\b/.test(text))
      return text;
  }
  return null;
}

// Commands that check a file under docs/research, from fenced code or from a workflow. The
// interpreter is written one way for all of them; everything after it is the page's own.
export function commandsIn(text, fenced) {
  const code = fenced
    ? [...text.matchAll(/^```\w*\n([\s\S]*?)^```/gm)].map((m) => m[1]).join("\n")
    : text;
  return code
    .replace(/\\\n\s*/g, " ")
    .split("\n")
    .map((line) =>
      line
        .replace(/\s+/g, " ")
        .replace(/ [>|].*$/, "")
        .trim()
    )
    .map((line) => {
      const python = line.match(/python[\d.]*"?(?: -B)? (tools\/\S+\.py .+)$/);
      return python ? `python3.12 -B ${python[1]}` : line;
    })
    .filter((line) => /\b(verify|inspect|compare\.py)\b/.test(line) && isCommand(line));
}

// The design page first, then a folder's own front pages, then the rest by name.
const rank = (path) => {
  const name = path.slice(RESEARCH.length + 1);
  if (!name.includes("/")) return /^(CONTINUATION|LOCAL|PHASE)_/.test(name) ? 3 : 0;
  const own = /^[^/]+\/README\.md$/.test(name) ? 1 : /^[^/]+\/RESULTS\.md$/.test(name) ? 2 : 4;
  // A follow-up study, numbered with a letter, comes after the study it follows.
  return own + (/-phase-\d+[a-z]/.test(name) ? 0.5 : 0);
};
const ordered = (paths) => paths.sort((a, b) => rank(a) - rank(b) || (a < b ? -1 : 1));

export function loadPhases(root, readBound, { lanes = [], other = [] } = {}) {
  const listing = (path) => readdirSync(resolve(root, path), { withFileTypes: true });
  // A folder the lane loader already reads keeps its pages and its pack there.
  const taken = new Map([
    ...lanes.map((l) => [l.pages.readme.replace(/\/README\.md$/, ""), 1]),
    ...other.map((o) => [o.page.replace(/\/README\.md$/, ""), 0]),
  ]);
  const walk = (path) =>
    listing(path).flatMap((e) =>
      e.isDirectory() ? walk(`${path}/${e.name}`) : e.isFile() ? [`${path}/${e.name}`] : []
    );
  const found = new Map();
  const at = (n) => {
    if (!found.has(n)) found.set(n, { pages: [], seals: [], commands: new Set(), packs: 0 });
    return found.get(n);
  };
  for (const entry of listing(RESEARCH)) {
    const path = `${RESEARCH}/${entry.name}`;
    for (const n of numbersIn(path)) {
      if (taken.has(path)) at(n).packs += taken.get(path);
      else if (entry.isFile() && path.endsWith(".md")) at(n).pages.push(path);
      else if (entry.isDirectory()) {
        const files = walk(path);
        at(n).pages.push(...files.filter((f) => f.endsWith(".md")));
        for (const file of files.filter((f) => f.endsWith("/ROOT.sha256"))) {
          const folder = file.slice(0, -"/ROOT.sha256".length);
          const beside = SEALED.map((s) => `${folder}/${s}`).filter((s) => files.includes(s));
          requireThat(beside.length === 1, `${folder} has a root and no single sealed file`);
          const sha = readBound(root, file).text.trim();
          requireThat(/^[0-9a-f]{64}$/.test(sha), `${file} is not a SHA-256`);
          at(n).seals.push({
            id: folder.slice(RESEARCH.length + 1).replaceAll("/", "-"),
            path: beside[0],
            kind: beside[0].endsWith(".zip") ? "manifest" : "file",
            root: sha,
          });
        }
      }
    }
  }
  const last = Math.max(...found.keys());
  const texts = new Map();
  for (let n = 1; n <= last; n++) {
    requireThat(found.get(n)?.pages.length, `Phase ${n} has no page in ${RESEARCH}`);
    for (const path of ordered(found.get(n).pages))
      if (!texts.has(path)) texts.set(path, readBound(root, path));
  }
  // A command belongs to the phase of the first research file it names.
  const sources = [
    ...[...texts.values()].map((doc) => [doc.text, true]),
    [readBound(root, "README.md").text, true],
    ...listing(WORKFLOWS)
      .filter((e) => e.isFile() && /\.ya?ml$/.test(e.name))
      .map((e) => [readBound(root, `${WORKFLOWS}/${e.name}`).text, false]),
  ];
  for (const [text, fenced] of sources)
    for (const command of commandsIn(text, fenced)) {
      const path = command.match(/docs\/research\/[\w./-]+/)?.[0];
      if (!path || taken.has(path.split("/").slice(0, 3).join("/"))) continue;
      for (const n of numbersIn(path)) found.get(n)?.commands.add(command);
    }
  const phases = [...found.keys()]
    .sort((a, b) => a - b)
    .map((n) => {
      const { pages, seals, commands, packs } = found.get(n);
      const read = pages.map((path) => texts.get(path).text);
      const pick = (f) => read.reduce((hit, text) => hit ?? f(text), null);
      const title = pick((text) => subject(heading(text))) ?? pick(heading);
      // A folder's own front page describes the phase better than the plan written before it.
      const front = pages.findIndex((path) => rank(path) === 1);
      const summary =
        (front >= 0 && phaseSummary(read[front])) || pick(phaseSummary) || pick(heading);
      requireThat(title && summary, `Phase ${n} has no heading`);
      return {
        id: String(n),
        title: capital(plain(title)),
        summary,
        // The earliest date that one of its front pages opens with.
        date:
          pages
            .filter((path) => rank(path) < 4)
            .map((path) => firstDate(texts.get(path).text))
            .filter(Boolean)
            .sort()[0] ?? null,
        packs,
        pages,
        seals: seals.sort((a, b) => a.id.localeCompare(b.id, "en", { numeric: true })),
        commands: [...commands],
        views: [],
      };
    });
  const dateOf = new Map(phases.flatMap((p) => p.pages.map((path) => [path, p.date])));
  const documents = [...texts].map(([path, doc]) => ({
    id: path,
    path,
    title: heading(doc.text) ?? path,
    text: doc.text,
    reviewed: firstDate(doc.text) ?? dateOf.get(path) ?? "2026",
    sha256: doc.sha256,
    url: null,
    kind: "phase",
  }));
  return { phases, documents };
}
