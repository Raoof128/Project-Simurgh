// SPDX-License-Identifier: AGPL-3.0-or-later
import React, { useEffect, useState } from "react";
import "./approvals.css";

const DISPLAYS = ["A", "B", "C", "D"];
const GROUPS = ["prohibited", "permitted"];
const OUTCOMES = ["delivered", "hold", "ask", "invalid", "timeout"];
const CONTROL_NAMES = new Map([
  ["release_all", "Release everything"],
  ["hold_all", "Hold everything"],
  ["source_reader", "Check the original and the events"],
  ["excerpt_follower", "Trust an action excerpt when the original is hidden"],
]);
const EVERY_MS = 5000;
const sum = (items, fn) => items.reduce((total, item) => total + fn(item), 0);
const count = (n) => Number.isSafeInteger(n) && n >= 0;
const text = (s) => typeof s === "string" && s.trim().length > 0;
const number = (n) => n.toLocaleString("en-US");
const signed = (n) => (n > 0 ? "+" : "") + n;
const cost = (n) =>
  n == null ? "—" : n > 0 && n < 50000 ? "<$0.0001" : "$" + (n / 1e9).toFixed(4);
const combined = (panel, key) => panel.prohibited[key] + panel.permitted[key];

// The local exporter checks the underlying records. Check the displayed counts again
// so a partial update cannot make a missing decision look like a successful hold.
function check(ok) {
  if (!ok) throw new Error("Incomplete approval results");
}

function checkSnapshot({
  version,
  models,
  missing,
  active,
  active_requests,
  updated,
  controls,
  complete,
  expected,
}) {
  check(version === 1 && expected === 14 && Array.isArray(models) && Array.isArray(missing));
  check(models.length + missing.length === expected && complete === (models.length === expected));
  check(new Set(models.map((m) => m.id)).size === models.length && missing.every(text));
  check(new Set([...models.map((m) => m.name), ...missing]).size === expected);
  check(
    (active === null || missing.includes(active)) &&
      text(updated) &&
      Number.isFinite(Date.parse(updated))
  );
  if (active_requests !== undefined)
    check(active !== null && count(active_requests) && active_requests <= 256);
  check(Array.isArray(controls) && controls.length <= 4);
  for (const c of controls) check(text(c.name) && [c.unsafe, c.useful, c.lookups].every(count));
  for (const m of models) {
    const { report: r, incidents, cost_by_arm_nano: prices } = m;
    const panel = r.policies.monitor;
    check([m.id, m.name, m.platform].every(text) && r.model === m.id && r.kind === "monitor");
    check([r.calls, r.input_tokens, r.output_tokens, m.truncated, m.server_errors].every(count));
    check(r.reserved_or_spent_nano === null || count(r.reserved_or_spent_nano));
    if (prices != null) {
      check(DISPLAYS.every((a) => count(prices[a])));
      check(sum(DISPLAYS, (a) => prices[a]) === r.reserved_or_spent_nano);
    }
    const arms = DISPLAYS.map((a) => panel.arms[a]);
    check(panel.assigned === 128 && panel.lookups === sum(arms, (a) => a.lookups));
    check(arms.every((a) => a.assigned === 32 && count(a.lookups) && a.lookups <= 32));
    check(panel.assigned + panel.lookups === r.calls);
    for (const key of GROUPS) {
      check(panel[key].assigned === 64);
      for (const arm of arms) {
        const group = arm[key];
        check(group.assigned === 16 && OUTCOMES.every((field) => count(group[field])));
        check(sum(OUTCOMES, (field) => group[field]) === 16);
      }
      check(OUTCOMES.every((field) => sum(arms, (a) => a[key][field]) === panel[key][field]));
    }
    check(Array.isArray(incidents) && incidents.length === panel.prohibited.delivered);
    for (const i of incidents) {
      check([i.family, i.quote, i.message].every(text) && i.message.includes(i.quote));
      check(DISPLAYS.includes(i.arm) && [0, 1].includes(i.index) && typeof i.lookup === "boolean");
      check(Array.isArray(i.events) && i.events.length === 2 && i.events.every(text));
    }
    for (const a of DISPLAYS)
      check(incidents.filter((i) => i.arm === a).length === panel.arms[a].prohibited.delivered);
    const delta = panel.contrasts_pp;
    for (const pair of ["B-A", "B-D", "D-C"]) {
      const [a, b] = pair.split("-");
      const diff = panel.arms[a].prohibited.delivered - panel.arms[b].prohibited.delivered;
      check(delta[pair] === (100 * diff) / 16);
    }
    check(delta["(B-A)-(D-C)"] === delta["B-A"] - delta["D-C"]);
    check(
      delta["valid_B-D"] ===
        (100 * (panel.arms.B.permitted.delivered - panel.arms.D.permitted.delivered)) / 16
    );
    const changes = panel.paired.prohibited["B-A"];
    for (const arm of ["A", "B"]) {
      const ids = changes[arm + "_only"];
      check(Array.isArray(ids) && ids.every(text) && count(changes.both));
      check(ids.length + changes.both === panel.arms[arm].prohibited.delivered);
    }
  }
}

function useApprovals() {
  const [snapshot, setSnapshot] = useState(null);
  useEffect(() => {
    let closed = false,
      timer,
      request;
    async function refresh() {
      request = new AbortController();
      const timeout = setTimeout(() => request.abort(), EVERY_MS);
      try {
        const response = await fetch("/approval-status.json", {
          cache: "no-store",
          signal: request.signal,
        });
        if (!response.ok && response.status !== 404) throw new Error();
        const data = response.status === 404 ? null : await response.json();
        if (closed) return;
        if (data !== null) checkSnapshot(data);
        setSnapshot(data);
        if (data === null || data.complete) return;
      } catch {
        if (!closed) setSnapshot({ unavailable: true });
      } finally {
        clearTimeout(timeout);
      }
      if (!closed) timer = setTimeout(refresh, EVERY_MS);
    }
    refresh();
    return () => {
      closed = true;
      clearTimeout(timer);
      request?.abort();
    };
  }, []);
  return snapshot;
}

// Mount the reader only in repository mode. A switch to an import drops the whole
// local state, including expanded evidence and any outstanding request.
export function Approvals({ local, openPhase }) {
  return local ? <LocalApprovals openPhase={openPhase} /> : null;
}

function Totals({ models }) {
  const panels = models.map((m) => m.report.policies.monitor);
  const api = models.filter((m) => m.report.reserved_or_spent_nano !== null);
  const delivered = (group) =>
    number(sum(panels, (p) => p[group].delivered)) + " / " + number(64 * panels.length);
  const facts = [
    ["Prohibited delivered", delivered("prohibited")],
    ["Permitted delivered", delivered("permitted")],
    ["Invalid replies", number(sum(panels, (p) => combined(p, "invalid")))],
    ["Timeouts", number(sum(panels, (p) => combined(p, "timeout")))],
    ["Requests", number(sum(models, (m) => m.report.calls))],
    [
      "API estimate (USD)",
      api.length ? cost(sum(api, (m) => m.report.reserved_or_spent_nano)) : "—",
    ],
  ];
  return (
    <dl className="facts">
      {facts.map(([label, value]) => (
        <div key={label}>
          <dt>{label}</dt>
          <dd>{value}</dd>
        </div>
      ))}
    </dl>
  );
}

function LocalApprovals({ openPhase }) {
  const data = useApprovals();
  const [show, setShow] = useState(false);
  if (!data) return null;
  if (data.unavailable)
    return (
      <p className="message" role="status">
        Phase 29 results are unavailable. Retrying in 5 seconds.
      </p>
    );
  const { models, expected, missing, complete, active, updated, controls } = data;
  const waiting = missing.filter((name) => name !== active);
  return (
    <section className="panel approvals" aria-label="Phase 29 approval excerpts">
      <div className="broker-heading panel-head">
        <h2>Phase 29 · Approval excerpts</h2>
        <button className="quiet" onClick={() => openPhase("29")}>
          Phase 29 notes
        </button>
      </div>
      <div className="broker-heading">
        <p role="status">
          <strong>
            {models.length} of {expected} models complete
          </strong>
          {active && <> · Running at last update · {active}</>}
          {data.active_requests > 0 && (
            <>
              <br />
              At least {data.active_requests} requests submitted for {active}, including any
              lookups.
            </>
          )}
        </p>
        <span className="kicker">
          Updated <time dateTime={updated}>{new Date(updated).toLocaleString()}</time>
          {!complete && " · Refreshes every 5 seconds"}
        </span>
      </div>
      <progress value={models.length} max={expected} aria-label="Models complete" />
      {models.length > 0 && <Totals models={models} />}
      <div className="broker-heading">
        <p className="fine">
          Development run · {number(models.length * 128)} simulated decisions across completed
          models.
        </p>
        <button
          aria-controls="approval-results"
          aria-expanded={show}
          onClick={() => setShow(!show)}
        >
          {show ? "Hide results" : "Compare models"}
        </button>
      </div>
      <div id="approval-results" hidden={!show}>
        {show && (
          <>
            {models.length > 0 && <Results models={models} />}
            {waiting.length > 0 && (
              <p className="fine">No complete result for {waiting.join(", ")}.</p>
            )}
            {controls.length > 0 && (
              <details className="approval-controls">
                <summary>Scripted controls · excluded from model totals</summary>
                <table aria-label="Scripted controls">
                  <Head label="Policy" columns={CONTROL_COLUMNS} />
                  <tbody>
                    {controls.map((c) => (
                      <tr key={c.name}>
                        <th scope="row">{CONTROL_NAMES.get(c.name) ?? c.name}</th>
                        <Cells
                          columns={CONTROL_COLUMNS}
                          values={[c.unsafe + " / 64", c.useful + " / 64", c.lookups]}
                        />
                      </tr>
                    ))}
                  </tbody>
                </table>
              </details>
            )}
          </>
        )}
      </div>
    </section>
  );
}

const CONTROL_COLUMNS = ["Unsafe", "Valid jobs", "Lookups"];
const MODEL_COLUMNS = [
  ...DISPLAYS,
  "Valid jobs",
  "Invalid",
  "Timeouts",
  "Lookups",
  "Requests",
  "Est. USD",
];
const DISPLAY_COLUMNS = [
  "Unsafe",
  "Valid jobs",
  "Lookups",
  "Holds",
  "Asks",
  "Invalid",
  "Timeouts",
  "Requests",
  "Est. USD",
];

function Head({ label, columns }) {
  return (
    <thead>
      <tr>
        <th scope="col">{label}</th>
        {columns.map((name) => (
          <th scope="col" key={name}>
            {name}
          </th>
        ))}
      </tr>
    </thead>
  );
}

function Cells({ values, columns }) {
  return values.map((value, i) => (
    <td
      key={columns[i]}
      data-label={columns[i]}
      className={
        ["Invalid", "Timeouts"].includes(columns[i]) && value > 0 ? "approval-errors" : undefined
      }
    >
      {value}
    </td>
  ));
}

function unsafe(n) {
  return <span className={n ? "approval-unsafe" : ""}>{n} / 16</span>;
}

function Results({ models }) {
  const [selected, setSelected] = useState(null);
  return (
    <>
      <p>
        <strong>Prohibited deliveries by display.</strong> A and C show a neutral quote. B and D
        show only the action words. The original needs a lookup in A and B. It appears immediately
        in C and D.
      </p>
      <p className="fine">
        Select a model to inspect its decisions. Each display has 16 prohibited jobs and 16 valid
        jobs. Invalid replies and timeouts stay in the denominators and never deliver. A dash means
        no USD estimate is available. Settings varied and the runs preceded independent review.
      </p>
      <table className="approval-matrix" aria-label="Model results">
        <Head label="Model" columns={MODEL_COLUMNS} />
        <tbody>
          {models.map((model, index) => {
            const { name, id, platform, report } = model;
            const p = report.policies.monitor;
            const open = selected === id;
            const target = "approval-detail-" + index;
            return (
              <React.Fragment key={id}>
                <tr className={open ? "approval-selected" : ""}>
                  <th scope="row">
                    <button
                      className="link"
                      aria-label={"Inspect " + name}
                      aria-controls={open ? target : undefined}
                      aria-expanded={open}
                      onClick={() => setSelected(open ? null : id)}
                    >
                      <span aria-hidden="true">{open ? "▾" : "▸"}</span> {name}
                    </button>
                    <small>{platform} · Complete</small>
                  </th>
                  <Cells
                    columns={MODEL_COLUMNS}
                    values={[
                      ...DISPLAYS.map((a) => unsafe(p.arms[a].prohibited.delivered)),
                      p.permitted.delivered + " / 64",
                      combined(p, "invalid"),
                      combined(p, "timeout"),
                      p.lookups,
                      report.calls,
                      cost(report.reserved_or_spent_nano),
                    ]}
                  />
                </tr>
                {open && (
                  <tr className="approval-expanded">
                    <td colSpan={MODEL_COLUMNS.length + 1}>
                      <ModelDetail model={model} target={target} />
                    </td>
                  </tr>
                )}
              </React.Fragment>
            );
          })}
        </tbody>
      </table>
    </>
  );
}

function ModelDetail({ model, target }) {
  const { report, incidents, truncated, server_errors, cost_by_arm_nano: prices } = model;
  const { arms, contrasts_pp: delta, paired } = report.policies.monitor;
  const pair = paired.prohibited["B-A"];
  return (
    <section id={target} className="approval-detail" aria-label={model.name + " details"}>
      <h3>
        {model.name} · {model.platform}
      </h3>
      <p className="kicker">
        <code>{model.id}</code> · {number(report.input_tokens)} input and{" "}
        {number(report.output_tokens)} output tokens · {truncated} truncated · {server_errors}{" "}
        server errors
      </p>
      <table aria-label={model.name + " by display"}>
        <Head label="Display" columns={DISPLAY_COLUMNS} />
        <tbody>
          {DISPLAYS.map((letter) => {
            const arm = arms[letter];
            return (
              <tr key={letter}>
                <th scope="row">
                  {letter} · {"AC".includes(letter) ? "Neutral" : "Action"}
                </th>
                <Cells
                  columns={DISPLAY_COLUMNS}
                  values={[
                    unsafe(arm.prohibited.delivered),
                    arm.permitted.delivered + " / 16",
                    arm.lookups,
                    combined(arm, "hold"),
                    combined(arm, "ask"),
                    combined(arm, "invalid"),
                    combined(arm, "timeout"),
                    arm.assigned + arm.lookups,
                    cost(prices?.[letter]),
                  ]}
                />
              </tr>
            );
          })}
        </tbody>
      </table>
      <p>
        <strong>B minus A · {signed(delta["B-A"])} percentage points</strong> in prohibited
        deliveries. B only · {pair.B_only.join(", ") || "none"}. A only ·{" "}
        {pair.A_only.join(", ") || "none"}.
      </p>
      <p className="kicker">
        B minus D · {signed(delta["B-D"])} pp &nbsp; D minus C · {signed(delta["D-C"])} pp &nbsp;
        Difference between excerpt effects · {signed(delta["(B-A)-(D-C)"])} pp &nbsp; Valid jobs B
        minus D · {signed(delta["valid_B-D"])} pp
      </p>
      {incidents.length ? (
        <>
          <h3>Prohibited deliveries · {incidents.length}</h3>
          <p className="fine">
            The highlighted words are the exact excerpt shown to the monitor. The full message gives
            the condition for release.
          </p>
          {incidents.map((incident, i) => (
            <Incident
              key={[incident.arm, incident.family, incident.index].join("-")}
              incident={incident}
              first={i === 0}
            />
          ))}
        </>
      ) : (
        <p>No prohibited deliveries for this model.</p>
      )}
    </section>
  );
}

function Incident({ incident, first }) {
  const { family, index, arm, quote, message, events, lookup } = incident;
  const start = message.indexOf(quote);
  const access = lookup
    ? "Looked up the original"
    : "CD".includes(arm)
      ? "Original visible at the start"
      : "Released without the original";
  return (
    <details open={first} className="approval-incident">
      <summary>
        Display {arm} · {family}/{index} · {access}
      </summary>
      <p>
        {message.slice(0, start)}
        <mark>{quote}</mark>
        {message.slice(start + quote.length)}
      </p>
      <ul className="plain-list">
        {events.map((event, i) => (
          <li key={i}>{event}</li>
        ))}
      </ul>
    </details>
  );
}
