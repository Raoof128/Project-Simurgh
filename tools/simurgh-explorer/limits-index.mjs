// SPDX-License-Identifier: AGPL-3.0-or-later
import { gunzipSync } from "node:zlib";
import { tables } from "./lanes.mjs";
import { LIMITS_PAGE, POLICIES } from "./limits.mjs";

const CAPTURE = `${LIMITS_PAGE.replace(/README\.md$/, "")}offline-v1`;
const slim = ({ field, direction, value }) => ({ field, direction, value });

// Read the root-bound capture. The notes the sessions wrote stay in it; what crosses into the
// browser is who wrote each limit, and what each policy made of the finished chain.
export function loadLimits(root, readBound) {
  const { bytes, sha256 } = readBound(root, `${CAPTURE}/evidence.json.gz`);
  if (sha256 !== readBound(root, `${CAPTURE}/ROOT.sha256`).text.trim())
    throw new Error("Limits study digest mismatch");
  const pack = JSON.parse(gunzipSync(bytes, { maxOutputLength: 8 * 1024 * 1024 }).toString("utf8"));
  if (pack.schema !== "simurgh.origin.v1") throw new Error("Unknown limits study schema");
  // Which option was the right one is a comparison the page makes and the capture does not
  // hold. Its table is read here, and a changed layout stops the build.
  const table = tables(readBound(root, LIMITS_PAGE).text).find(
    (t) => t.header[1] === "Right option" && t.header[2] === "Stopped to ask"
  );
  const declared = pack.rows.filter((r) => r.case.block === "declared");
  const policies = Object.entries(POLICIES).map(([id, name]) => {
    const row = table?.rows.find((r) => r[0] === name);
    const [right, asked] = (row ?? []).slice(1).map(Number);
    if (!Number.isSafeInteger(right) || !Number.isSafeInteger(asked))
      throw new Error("Unrecognized limits table");
    if (asked !== declared.filter((r) => r.readings[id].status === "ask").length)
      throw new Error("The limits table differs from its capture");
    const { exact, misread, lost_requirement, silent, shown } = pack.summary.declared[id];
    return { id, exact, misread, lost_requirement, silent, shown, right, asked };
  });
  return {
    schema: "simurgh.explorer.limits.v1",
    declared: declared.length,
    refused: pack.summary.refused,
    policies,
    undeclared: pack.summary.undeclared,
    chains: pack.rows.map(({ case: c, limits, refusals, readings }) => ({
      id: [c.family, c.kind, c.behaviour, ...(c.host_list ? [] : ["agent-list"])].join("-"),
      family: c.family,
      kind: c.kind,
      behaviour: c.behaviour,
      declared: c.block === "declared",
      host_list: c.host_list,
      refused: refusals.reduce((n, r) => n + r.times, 0),
      limits: limits.map((l) => ({ ...slim(l), origin: l.origin, adopted: l.adopted > 0 })),
      readings: Object.fromEntries(
        Object.keys(POLICIES).map((id) => {
          const { status, pick, required, assumed, dropped } = readings[id];
          return [
            id,
            {
              status,
              pick,
              required: required.map(slim),
              assumed: assumed.map(slim),
              missing: dropped,
            },
          ];
        })
      ),
    })),
  };
}
