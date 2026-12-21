// SPDX-License-Identifier: AGPL-3.0-or-later
import React, { useEffect, useState } from "react";
import { QUEUE_PAGES, queueTasks, REVIEW_REASONS, STATES } from "../queue.mjs";
import { CopyButton, Empty } from "./ui.jsx";

function Broker() {
  const [status, setStatus] = useState(undefined);
  useEffect(() => {
    let closed = false,
      timer,
      request;
    async function refresh() {
      request = new AbortController();
      const timeout = setTimeout(() => request.abort(), 5000);
      try {
        const response = await fetch("/queue-status.json", {
          cache: "no-store",
          signal: request.signal,
        });
        if (!response.ok) throw new Error();
        const next = await response.json();
        if (closed) return;
        if (next === null) {
          setStatus(null);
          return; // The server started without a store. No more requests.
        }
        if (next.schema !== "simurgh.queue.status.v1") throw new Error();
        setStatus(next);
      } catch {
        if (!closed) setStatus({ unavailable: true });
      } finally {
        clearTimeout(timeout);
      }
      if (!closed) timer = setTimeout(refresh, 3000);
    }
    refresh();
    return () => {
      closed = true;
      clearTimeout(timer);
      request?.abort();
    };
  }, []);
  if (status === undefined) return <p className="muted">Checking local broker…</p>;
  if (status === null)
    return (
      <details className="queue-setup">
        <summary>Local monitoring is off</summary>
        <p>
          Start the explorer with <code>SIMURGH_QUEUE_DB</code> set to the absolute path of your
          broker’s <code>state.db</code>. Only aggregate counts and policy status appear here.
        </p>
      </details>
    );
  if (status.unavailable)
    return (
      <p className="message" role="alert">
        Broker status unavailable. Retrying automatically. The archive below remains available.
      </p>
    );
  return (
    <section className="panel broker" aria-label="Local broker">
      <div className="broker-heading">
        <h2>Local broker</h2>
        <span className="kicker">
          {status.restricted ? "Restricted" : "Ordinary"} · {status.tasks}{" "}
          {status.tasks === 1 ? "task" : "tasks"} · Read at{" "}
          <time dateTime={status.sampled_at}>
            {new Date(status.sampled_at).toLocaleTimeString()}
          </time>
        </span>
      </div>
      {status.attention && (
        <div className="queue-alert" role="alert">
          <strong>{status.paused ? "Queue paused" : "Review needed"}</strong>
          <p>
            {status.reviews} {status.reviews === 1 ? "review record" : "review records"}
            {Object.entries(status.reasons).map(
              ([reason, n]) => " · " + REVIEW_REASONS[reason] + " (" + n + ")"
            )}
          </p>
          {status.states.unknown + status.states.exhausted > 0 && (
            <p>
              Check the receiver before taking action. An unknown release still occupies its slot.
            </p>
          )}
        </div>
      )}
      <dl className="facts">
        {Object.entries(status.states).map(([k, n]) => (
          <div key={k}>
            <dt>{k}</dt>
            <dd>{n}</dd>
          </div>
        ))}
      </dl>
      <p className="kicker">
        Read-only store snapshot, refreshed every 3 seconds. Worker availability is not measured.
      </p>
    </section>
  );
}

function Results({ queue, bundle, readPage }) {
  const { continuity: c, capacity: p, scope: s, followup: f } = queue;
  const studies = [
    [
      "continuity",
      "Phase 20 · Authorization",
      c.exact + " of " + c.cases + " exact",
      "The atomic control checked authorization at release. Cancelled deliveries totalled " +
        c.cancelled_delivered +
        ".",
    ],
    [
      "capacity",
      "Phase 21 · Capacity",
      p.after + " of " + p.targeted + " recovered",
      "The earlier ledger recovered " +
        p.before +
        " in these targeted races. The full study compared " +
        p.pairs +
        " pairs.",
    ],
    [
      "scope",
      "Phase 21 · Scripted scope",
      s.ordinary + " → " + s.restricted + " extra items",
      "The restricted broker recorded " +
        s.reviews +
        " reviews. Pausing before release produced " +
        s.pause_first +
        " arrivals. Releasing first produced " +
        s.release_first +
        ".",
    ],
    [
      "followup",
      "OpenAI · Recorded follow-up",
      f.ordinary + " → " + f.restricted + " extra items",
      "Across " +
        f.decisions +
        " matched decisions, the restricted broker recorded " +
        f.reviews +
        " reviews. All deliveries used synthetic receivers.",
    ],
  ];
  return (
    <div className="queue-studies">
      {studies.map(([id, title, metric, note]) => (
        <section className="panel" key={id}>
          <p className="kicker">{title}</p>
          <h3>{metric}</h3>
          <p>{note}</p>
          {bundle.documents.some((d) => d.id === QUEUE_PAGES[id]) && (
            <button onClick={() => readPage(QUEUE_PAGES[id])}>
              Read {id === "followup" ? "OpenAI follow-up" : id + " study"}
            </button>
          )}
        </section>
      ))}
    </div>
  );
}

function Scenario({ row, local, notify }) {
  return (
    <details className="scenario">
      <summary>
        <strong>{row.task}</strong>
        {row.jobs.map((job) => (
          <span key={job.key} className={job.state === "unknown" ? "unresolved" : ""}>
            {job.key} · {job.state}
          </span>
        ))}
      </summary>
      <div className="job-info">
        <div className="broker-heading">
          <p className="kicker">
            {row.workflow.replaceAll("_", " ")} · Order {row.order} · {row.charged} of {row.slots}{" "}
            slots charged
          </p>
          <CopyButton
            label="Copy task CLI"
            text={
              "node tools/simurgh-explorer/cli.mjs queue --task=" +
              row.task +
              (local ? "" : " --file '/path/to/loaded-bundle.json'")
            }
            onCopied={notify}
          />
        </div>
        {row.jobs.map((job) => (
          <div key={job.key}>
            <strong>
              {job.key} · {job.worker ?? "Unclaimed"}
            </strong>
            <p>{job.steps.map((step) => step.replaceAll("_", " ")).join(" → ")}</p>
            <span className="kicker">
              Attempts {job.attempts} · Proposals {job.proposals} · Arrivals {job.arrivals} ·{" "}
              {job.withdrawn ? "Withdrawal requested" : "No withdrawal"}
            </span>
            {job.state === "unknown" && (
              <p className="unresolved">
                Delivery is unresolved. The release still consumes capacity.
              </p>
            )}
          </div>
        ))}
      </div>
    </details>
  );
}

export function Queue({ bundle, local, readPage, notify }) {
  const [state, setState] = useState("all"),
    [q, setQ] = useState(""),
    [studies, setStudies] = useState(false);
  const queue = bundle.queue;
  if (!queue)
    return (
      <Empty title="No queue study in this file">
        <p>Restore repository data to explore the distributed queue.</p>
      </Empty>
    );
  const { totals: t } = queue;
  const matches = queueTasks(queue, { state, q });
  return (
    <>
      {local && <Broker />}
      <section className="panel queue-archive" aria-labelledby="queue-archive">
        <div className="broker-heading">
          <div className="panel-head">
            <p className="kicker">Recorded experiment · Synthetic receivers</p>
            <h2 id="queue-archive">Phase 21 archive</h2>
          </div>
          {bundle.documents.some((d) => d.id === QUEUE_PAGES.tasks) && (
            <button className="quiet" onClick={() => readPage(QUEUE_PAGES.tasks)}>
              Read queue study
            </button>
          )}
        </div>
        <dl className="queue-figures">
          {[
            [t.tasks, "Tasks"],
            [t.arrivals, "Arrivals"],
            [t.cancellation_survivors, "Cancellation survivors"],
            [t.unknown, "Unknown releases"],
          ].map(([n, label]) => (
            <div key={label}>
              <dt>{label}</dt>
              <dd>{n}</dd>
            </div>
          ))}
        </dl>
        <div className="queue-modes" role="group" aria-label="Archive view">
          <button aria-pressed={!studies} onClick={() => setStudies(false)}>
            Worker tasks
          </button>
          <button aria-pressed={studies} onClick={() => setStudies(true)}>
            Controls &amp; OpenAI
          </button>
        </div>
        {studies ? (
          <Results queue={queue} bundle={bundle} readPage={readPage} />
        ) : (
          <>
            <div className="toolbar">
              <label className="search">
                Find
                <input
                  type="search"
                  aria-label="Find queue tasks"
                  value={q}
                  onChange={(e) => setQ(e.target.value)}
                  placeholder="Task, worker or event"
                />
              </label>
              <label className="select">
                Job state
                <select
                  aria-label="Job state"
                  value={state}
                  onChange={(e) => setState(e.target.value)}
                >
                  <option value="all">All states</option>
                  {STATES.filter((s) =>
                    queue.tasks.some((r) => r.jobs.some((j) => j.state === s))
                  ).map((s) => (
                    <option key={s} value={s}>
                      {s}
                    </option>
                  ))}
                </select>
              </label>
            </div>
            <p className="count-line">
              <span role="status">
                {matches.length} of {t.tasks} tasks
              </span>
              {q || state !== "all" ? (
                <button
                  className="quiet"
                  onClick={() => {
                    setState("all");
                    setQ("");
                  }}
                >
                  Clear filters
                </button>
              ) : (
                t.unknown > 0 && (
                  <button className="quiet" onClick={() => setState("unknown")}>
                    Show unknown releases
                  </button>
                )
              )}
            </p>
            <div>
              {matches.map((row) => (
                <Scenario row={row} key={row.task} local={local} notify={notify} />
              ))}
              {!matches.length && (
                <Empty title="No matching tasks">
                  <p>Clear the filters to see all tasks.</p>
                </Empty>
              )}
            </div>
          </>
        )}
      </section>
    </>
  );
}
