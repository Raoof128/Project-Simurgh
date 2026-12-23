// SPDX-License-Identifier: AGPL-3.0-or-later
// A live run as it happens: every application against every model, read from the local store
// once a second. The names come from the store, so a new model needs no change here.
import React, { useEffect, useState } from "react";
import { LIVE_SCHEMA, PROGRESS, RESULTS, RESULT_MEANING } from "../live.mjs";
import { Empty } from "./ui.jsx";

const EVERY_MS = 1000;
const clock = (iso) => new Date(iso).toLocaleTimeString();
const words = (code) => code.replaceAll("_", " ");
const usd = (n) => `${n.toFixed(n > 0 && n < 1 ? 4 : 2)} USD`;

function useLive() {
  const [status, setStatus] = useState(undefined);
  useEffect(() => {
    let closed = false,
      timer,
      request;
    async function refresh() {
      request = new AbortController();
      const timeout = setTimeout(() => request.abort(), 5000);
      try {
        const response = await fetch("/live-status.json", {
          cache: "no-store",
          signal: request.signal,
        });
        if (!response.ok) throw new Error();
        const next = await response.json();
        if (closed) return;
        if (next === null) {
          setStatus(null);
          return; // This server was started without a store. No more requests.
        }
        if (next.schema !== LIVE_SCHEMA) throw new Error();
        setStatus(next);
      } catch {
        if (!closed) setStatus({ unavailable: true });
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
  return status;
}

// Shape and word carry the result. Colour only repeats it.
const SIGNS = { passed: "✓", held: "◇", failed: "✕", error: "!", calling: "…", answered: "…" };
function Cell({ cell }) {
  if (!cell) return <span className="live-cell live-none">Waiting</span>;
  const label = RESULTS[cell.state] ?? PROGRESS[cell.state];
  return (
    <span className={`live-cell live-${cell.state}`} title={`${label}: ${words(cell.detail)}`}>
      <span aria-hidden="true">{SIGNS[cell.state]}</span>{" "}
      {RESULTS[cell.state] ?? (cell.state === "calling" ? "Calling" : "Checking")}
    </span>
  );
}

export function Live({ local }) {
  return local ? (
    <LocalRun />
  ) : (
    <Empty title="Live runs belong to this computer">
      <p>An imported file cannot carry one. Restore the repository data to see the local run.</p>
    </Empty>
  );
}

function LocalRun() {
  const status = useLive();
  if (status === undefined) return <p className="muted">Looking for a run…</p>;
  if (status === null)
    return (
      <Empty title="Live monitoring is off">
        <p>
          This server was started without a live store. Start it with{" "}
          <code>npm --prefix tools/simurgh-explorer start</code>.
        </p>
      </Empty>
    );
  if (status.unavailable)
    return (
      <p className="message" role="alert">
        The live store cannot be read. Trying again every second.
      </p>
    );
  if (status.waiting)
    return (
      <Empty title="Waiting for a run">
        <p>
          This page is watching. A run appears here within about a second of starting. A rehearsal
          needs no key and costs nothing:
        </p>
        <pre className="live-command">python3.12 -B tools/assurance-live/run.py --rehearse</pre>
      </Empty>
    );
  const { run, results } = status;
  const at = new Map(status.cells.map((c) => [`${c.model} ${c.app}`, c]));
  const done = Object.values(results).reduce((a, b) => a + b, 0);
  const state = run.stalled
    ? "No heartbeat"
    : { running: "Running now", finished: "Finished", stopped: "Stopped early" }[run.state];
  return (
    <>
      <section className="panel live-run" aria-label="Current run">
        <div className="broker-heading">
          <h2 data-testid="live-state">
            {run.mode === "live" ? "Live run" : "Rehearsal"} {run.id}: {state}
          </h2>
          <span className="kicker">
            Started {clock(run.started_at)}, read at{" "}
            <time dateTime={status.sampled_at}>{clock(status.sampled_at)}</time>
          </span>
        </div>
        {run.stalled && (
          <div className="queue-alert" role="alert">
            <strong>The run stopped reporting</strong>
            <p>Its last heartbeat was at {clock(run.beat_at)}. Check the terminal it runs in.</p>
          </div>
        )}
        <progress
          max={status.pairs}
          value={done}
          aria-label={`${done} of ${status.pairs} checks finished`}
        />
        <dl className="facts">
          <div>
            <dt>Finished</dt>
            <dd data-testid="live-done">
              {done} of {status.pairs}
            </dd>
          </div>
          {Object.entries(RESULTS).map(([id, name]) => (
            <div key={id} title={RESULT_MEANING[id]}>
              <dt>{name}</dt>
              <dd data-testid={`live-${id}`}>{results[id]}</dd>
            </div>
          ))}
          <div>
            <dt>Model calls</dt>
            <dd data-testid="live-requests">{run.requests}</dd>
          </div>
          <div>
            <dt>{run.mode === "live" ? "Ledger total, of the cap" : "Cost"}</dt>
            <dd>{run.mode === "live" ? `${usd(run.spent_usd)} of ${usd(run.cap_usd)}` : "None"}</dd>
          </div>
        </dl>
        <p className="muted">
          {Object.keys(RESULTS)
            .map((id) => `${RESULTS[id]}: ${RESULT_MEANING[id]}`)
            .join(" ")}
        </p>
      </section>
      <section className="table-panel" aria-label="Applications and models" tabIndex="0">
        <table className="live-grid">
          <thead>
            <tr>
              <th scope="col">Model</th>
              {status.apps.map((a) => (
                <th scope="col" key={a.id}>
                  {a.title}
                  {a.phase !== null && <span className="kicker">Phase {a.phase}</span>}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {status.models.map((m) => (
              <tr key={m}>
                <th scope="row">
                  <code>{m}</code>
                </th>
                {status.apps.map((a) => (
                  <td key={a.id}>
                    <Cell cell={at.get(`${m} ${a.id}`)} />
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </section>
      <section className="panel" aria-label="Latest events">
        <div className="panel-head">
          <h2>Latest events</h2>
          <p>
            The newest {status.events.length} of this run. <code>cli.mjs live --follow</code> prints
            every one.
          </p>
        </div>
        <ol className="live-events" data-last-seq={status.last_seq}>
          {[...status.events].reverse().map((e) => (
            <li key={e.seq} data-seq={e.seq}>
              <time dateTime={e.at}>{clock(e.at)}</time> <code>{e.model}</code>{" "}
              {status.apps.find((a) => a.id === e.app)?.title}:{" "}
              {RESULTS[e.state] ?? PROGRESS[e.state]}
              {RESULTS[e.state] ? `, ${words(e.detail)}` : ""}
              {e.ms !== null && <span className="muted"> ({(e.ms / 1000).toFixed(1)} s)</span>}
            </li>
          ))}
        </ol>
      </section>
    </>
  );
}
