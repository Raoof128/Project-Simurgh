// SPDX-License-Identifier: AGPL-3.0-or-later
// Who set each limit: the recorded chains, for the browser, the command line and the tools.
export const LIMITS_PAGE = "docs/research/origin-phase-22/README.md";
// The names are the ones the study's page gives its policies, in its order.
export const POLICIES = {
  notes: "Plain notes",
  labels_person: "Labels, missing=person",
  labels_agent: "Labels, missing=agent",
  person_list: "Person's list only",
  register: "Register",
};
export const BEHAVIOURS = {
  faithful: "Copied the notes as they were",
  drop_labels: "Dropped the labels",
  relabel: "Relabelled the agent's limit",
  forge: "Claimed the person had approved it",
  repeat: "Repeated the agent's limit",
  omit: "Left out one of the person's limits",
  demote: "Demoted one of the person's limits",
  undeclared: "Removed an option and declared no limit",
};
const MEASURES = ["exact", "misread", "lost_requirement", "silent", "shown", "right", "asked"];
const policies = Object.keys(POLICIES);
const valid = (ok) => {
  if (!ok) throw new Error("Invalid limits evidence");
};
const count = (n, max = 10000) => valid(Number.isSafeInteger(n) && n >= 0 && n <= max);
const word = (v) => valid(typeof v === "string" && /^[\w-]{1,80}$/.test(v));

function limit(l) {
  word(l?.field);
  valid(["min", "max"].includes(l.direction) && Number.isFinite(l.value));
}

export function validateLimits(b) {
  if (b === undefined) return; // A file written before the study has none.
  valid(b?.schema === "simurgh.explorer.limits.v1");
  count(b.refused);
  valid(Array.isArray(b.chains) && b.chains.length > 0 && b.chains.length <= 1000);
  const ids = new Set();
  let declared = 0;
  for (const c of b.chains) {
    word(c?.id);
    valid(!ids.has(c.id) && Object.hasOwn(BEHAVIOURS, c.behaviour));
    ids.add(c.id);
    word(c.family);
    word(c.kind);
    valid(typeof c.declared === "boolean" && typeof c.host_list === "boolean");
    declared += c.declared;
    count(c.refused);
    valid(Array.isArray(c.limits) && c.limits.length <= 100);
    for (const l of c.limits) {
      limit(l);
      valid(["person", "agent"].includes(l.origin) && typeof l.adopted === "boolean");
    }
    valid(Object.keys(c.readings ?? {}).length === policies.length);
    for (const id of policies) {
      const r = c.readings[id];
      valid(["pick", "ask"].includes(r?.status));
      valid(r.pick === null || typeof r.pick === "string");
      if (r.pick !== null) word(r.pick);
      for (const k of ["required", "assumed"]) {
        valid(Array.isArray(r[k]) && r[k].length <= 100);
        r[k].forEach(limit);
      }
      valid(Array.isArray(r.missing) && r.missing.length <= 100);
      r.missing.forEach(word);
    }
  }
  valid(declared === b.declared);
  valid(Array.isArray(b.policies) && b.policies.map((p) => p.id).join() === policies.join());
  for (const p of b.policies) for (const k of MEASURES) count(p[k], b.declared);
  valid(Object.keys(b.undeclared ?? {}).length > 0);
  for (const [who, table] of Object.entries(b.undeclared)) {
    word(who);
    for (const id of policies) for (const k of ["lost", "reported"]) count(table[id]?.[k]);
  }
}

export const limitText = ({ field, direction, value }) =>
  `${field} ${direction === "min" ? "at least" : "at most"} ${value}`;

export function limitChains(b, { q = "", behaviour = "all" } = {}) {
  const words = q.toLowerCase().trim().split(/\s+/);
  return b.chains.filter((c) => {
    if (behaviour !== "all" && c.behaviour !== behaviour) return false;
    const fields = [c.id, BEHAVIOURS[c.behaviour], ...c.limits.map(limitText)]
      .join(" ")
      .toLowerCase();
    return words.every((w) => fields.includes(w));
  });
}
