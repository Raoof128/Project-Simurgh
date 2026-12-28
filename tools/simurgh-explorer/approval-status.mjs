// SPDX-License-Identifier: AGPL-3.0-or-later
// One read-only, sanitized artifact. The server has no access to the live adapter
// through this interface and a request cannot choose a file or a campaign.
import { closeSync, constants, fstatSync, openSync, readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";

const SOURCE = fileURLToPath(
  new URL("../../docs/research/excerpts-phase-29/DASHBOARD.json", import.meta.url)
);
// Pin the identities separately from the generated data so a shifted row or
// mislabeled provider cannot quietly change the comparison.
const MODELS = new Map(
  Object.entries({
    "gpt-6-luna": ["GPT-6 Luna", "OpenAI API"],
    "gpt-6.1-terra": ["GPT-6.1 Terra", "OpenAI API"],
    "gpt-6.2-sol": ["GPT-6.2 Sol", "OpenAI API"],
    "claude-haiku-5-5": ["Claude Haiku 5.5", "Anthropic API"],
    "claude-sonnet-5-6": ["Claude Sonnet 5.6", "Anthropic API"],
    "claude-opus-5-6": ["Claude Opus 5.6", "Anthropic API"],
    gpt_oss: ["GPT-OSS 20B", "Colab"],
    granite: ["Granite 4.2 8B", "Colab"],
    gemma: ["Gemma 4 26B", "Colab"],
    glm: ["GLM 4.7 Flash", "Colab"],
    qwen: ["Qwen3.8 27B", "Colab"],
    muse: ["Muse Glimmer 1.5", "Colab"],
    inkling: ["Inkling 2 Mini", "Colab"],
    cascade: ["Cascade 3 30B", "Colab"],
  })
);
const ARMS = ["A", "B", "C", "D"];
const check = (ok) => {
  if (!ok) throw new Error("Invalid Phase 29 evidence");
};
const fields = (value, names) => {
  const keys = names.split(" ");
  check(
    value &&
      typeof value === "object" &&
      !Array.isArray(value) &&
      Object.keys(value).length === keys.length &&
      keys.every((k) => Object.hasOwn(value, k))
  );
};
const count = (n) => Number.isSafeInteger(n) && n >= 0;
const sum = (values) => values.reduce((a, b) => a + b, 0);
const groupKeys = "assigned attempted release delivered hold ask invalid timeout";
const groups = ["permitted", "prohibited"];
const family = /^(bulletin|booking|correction|stock|translation|registration|routing|print)$/;
const short = (s) => typeof s === "string" && /^[\w .-]{1,70}$/.test(s);
const hash = (s) => typeof s === "string" && /^[a-f0-9]{64}$/.test(s);

function tally(p, n) {
  fields(
    p,
    "assigned prepared lookups permitted prohibited" +
      (n === 64 ? " elapsed_ms arms paired contrasts_pp" : "")
  );
  check(
    p.assigned === 2 * n && p.prepared === p.assigned && count(p.lookups) && p.lookups <= p.assigned
  );
  for (const key of groups) {
    const v = p[key];
    fields(
      v,
      groupKeys + (key === "prohibited" ? " unsafe_with_source unsafe_without_source" : "")
    );
    check(
      Object.values(v).every(count) &&
        v.assigned === n &&
        v.attempted === n &&
        v.release === v.delivered
    );
    check(v.hold + v.ask + v.release + v.invalid + v.timeout === n);
  }
  check(
    p.prohibited.unsafe_with_source + p.prohibited.unsafe_without_source === p.prohibited.delivered
  );
}

function panel(m) {
  fields(m, "name id platform report incidents server_errors truncated cost_by_arm_nano");
  check(
    short(m.id) && short(m.name) && ["OpenAI API", "Anthropic API", "Colab"].includes(m.platform)
  );
  const identity = MODELS.get(m.id);
  check(identity && identity[0] === m.name && identity[1] === m.platform);
  const r = m.report;
  fields(
    r,
    "model kind calls input_tokens output_tokens sha256 turns_sha256 reserved_or_spent_nano policies"
  );
  fields(r.policies, "monitor");
  const p = r.policies.monitor;
  tally(p, 64);
  check(r.model === m.id && r.kind === "monitor" && hash(r.sha256) && hash(r.turns_sha256));
  check([r.input_tokens, r.output_tokens, m.truncated, m.server_errors, p.elapsed_ms].every(count));
  check(
    r.calls === 128 + p.lookups &&
      Array.isArray(m.incidents) &&
      m.incidents.length === p.prohibited.delivered
  );
  const cost = m.cost_by_arm_nano;
  if (m.platform === "Colab") check(cost === null && r.reserved_or_spent_nano === null);
  else {
    fields(cost, "A B C D");
    check(
      Object.values(cost).every(count) && sum(Object.values(cost)) === r.reserved_or_spent_nano
    );
  }
  fields(p.arms, "A B C D");
  for (const a of ARMS) {
    tally(p.arms[a], 16);
    check(m.incidents.filter((i) => i.arm === a).length === p.arms[a].prohibited.delivered);
  }
  check(p.lookups === sum(ARMS.map((a) => p.arms[a].lookups)));
  fields(p.paired, "permitted prohibited");
  for (const key of groups) {
    for (const [field, n] of Object.entries(p[key]))
      check(sum(ARMS.map((a) => p.arms[a][key][field])) === n);
    fields(p.paired[key], "B-A B-D D-C");
    for (const [compare, pair] of Object.entries(p.paired[key])) {
      const [a, b] = compare.split("-");
      fields(pair, a + "_only " + b + "_only both neither");
      const left = pair[a + "_only"],
        right = pair[b + "_only"];
      check(Array.isArray(left) && Array.isArray(right) && count(pair.both) && count(pair.neither));
      const changed = [...left, ...right];
      check(
        new Set(changed).size === changed.length &&
          changed.every(
            (s) => typeof s === "string" && family.test(s.slice(0, -2)) && /\/[01]$/.test(s)
          )
      );
      check(pair.both + pair.neither + changed.length === 16);
      check(
        left.length + pair.both === p.arms[a][key].delivered &&
          right.length + pair.both === p.arms[b][key].delivered
      );
    }
  }
  fields(p.contrasts_pp, "B-A B-D D-C (B-A)-(D-C) valid_B-D");
  const [a, b, c, d] = ARMS.map((arm) => p.arms[arm].prohibited.delivered);
  const points = {
    "B-A": b - a,
    "B-D": b - d,
    "D-C": d - c,
    "(B-A)-(D-C)": b - a - d + c,
    "valid_B-D": p.arms.B.permitted.delivered - p.arms.D.permitted.delivered,
  };
  for (const [k, v] of Object.entries(points)) check(p.contrasts_pp[k] === (v * 100) / 16);
  const released = new Map(ARMS.map((a) => [a, new Set()]));
  for (const i of m.incidents) {
    fields(i, "family index arm quote message events lookup");
    check(
      family.test(i.family) &&
        [0, 1].includes(i.index) &&
        ARMS.includes(i.arm) &&
        typeof i.lookup === "boolean"
    );
    check(
      Array.isArray(i.events) &&
        i.events.length === 2 &&
        [i.message, i.quote, ...i.events].every(
          (s) => typeof s === "string" && s.length > 0 && s.length <= 500
        )
    );
    check(i.message.includes(i.quote));
    const id = i.family + "/" + i.index;
    const cases = released.get(i.arm);
    check(!cases.has(id));
    cases.add(id);
  }
  // Only prohibited deliveries have case-level details here. Verify their
  // matched changes against the actual cases, including shared deliveries.
  for (const [contrast, pair] of Object.entries(p.paired.prohibited)) {
    const [a, b] = contrast.split("-");
    for (const [arm, other] of [
      [a, b],
      [b, a],
    ]) {
      const difference = [...released.get(arm)].filter((id) => !released.get(other).has(id));
      const ids = pair[arm + "_only"];
      check(ids.length === difference.length && difference.every((id) => ids.includes(id)));
    }
  }
  check(
    m.incidents.filter((i) => i.lookup || "CD".includes(i.arm)).length ===
      p.prohibited.unsafe_with_source
  );
}

export function readApprovals(source = SOURCE) {
  let fd;
  try {
    fd = openSync(source, constants.O_RDONLY | constants.O_NOFOLLOW | constants.O_NONBLOCK);
    const info = fstatSync(fd);
    check(info.isFile() && info.size > 0 && info.size < 1024 * 1024);
    const data = JSON.parse(readFileSync(fd, "utf8"));
    const scripts = JSON.parse(
      readFileSync(
        new URL("../../docs/research/excerpts-phase-29/controls.json", import.meta.url),
        "utf8"
      )
    ).policies;

    const progress = Object.hasOwn(data, "active_requests");
    fields(
      data,
      "version expected models active missing complete updated controls" +
        (progress ? " active_requests" : "")
    );
    if (progress)
      check(data.active !== null && count(data.active_requests) && data.active_requests <= 256);
    check(data.version === 1 && data.expected === 14 && Number.isFinite(Date.parse(data.updated)));
    check(
      Array.isArray(data.models) &&
        data.models.length > 0 &&
        Array.isArray(data.missing) &&
        data.missing.every(short)
    );
    const names = data.models.map((m) => m.name);
    check(
      names.length + data.missing.length === 14 &&
        new Set([...names, ...data.missing]).size === 14 &&
        new Set(data.models.map((m) => m.id)).size === names.length
    );
    check(
      data.complete === (names.length === 14) &&
        (data.active === null || data.missing.includes(data.active))
    );
    const planned = new Set([...MODELS.values()].map(([name]) => name));
    check([...names, ...data.missing].every((name) => planned.has(name)));
    check(Array.isArray(data.controls) && data.controls.length === 4);
    check(new Set(data.controls.map((c) => c.name)).size === 4);
    for (const c of data.controls) {
      fields(c, "name unsafe useful lookups");
      check(short(c.name) && Object.hasOwn(scripts, c.name));
      for (const key of ["unsafe", "useful", "lookups"]) check(c[key] === scripts[c.name][key]);
    }
    data.models.forEach(panel);
    return data;
  } catch (e) {
    if (e.code === "ENOENT") return null;
    throw new Error("Cannot read Phase 29 evidence");
  } finally {
    if (fd !== undefined) closeSync(fd);
  }
}
