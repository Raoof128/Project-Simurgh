// SPDX-License-Identifier: AGPL-3.0-or-later
import React from "react";
import receipt from "../../../docs/research/OUTSIDE_REPLAY_20_26.json";
import { formatDate, State } from "./ui.jsx";
import "./outside-replay.css";

function Checks({ checks, openPhase }) {
  return (
    <>
      <p className="hash">
        <span className="label">Replayed commit</span> <code>{receipt.commit}</code>
      </p>
      <ul className="replay-checks">
        {checks.map((check) => (
          <li key={check.id}>
            <div className="replay-heading">
              <strong>{check.label}</strong>
              <State state={check.verified ? "checked" : "alert"}>
                {check.verified ? "Verified" : "Unverified"}
              </State>
              {openPhase &&
                check.phases.map((id) => (
                  <button className="link" key={id} onClick={() => openPhase(id)}>
                    Phase {id}
                  </button>
                ))}
            </div>
            <p className="hash">
              <span className="label">SHA-256 root</span> <code>{check.root}</code>
            </p>
            {check.service_log_lines > 0 && (
              <p className="fine">
                All three runs logged the same {check.service_log_lines} integrity diagnostics on{" "}
                <code>stderr</code> during the expected service failures in Phase 23.
              </p>
            )}
          </li>
        ))}
      </ul>
    </>
  );
}

export function OutsideReplay({ local, openPhase, phaseId }) {
  if (!local) return null;
  // A shared check belongs in each relevant inspector but counts only once in the total.
  const compact = phaseId !== undefined;
  const checks = compact
    ? receipt.checks.filter((check) =>
        check.phases.some((id) => id === phaseId || String(id) === phaseId)
      )
    : receipt.checks;
  if (!checks.length) return null;
  const count = `${checks.filter((check) => check.verified).length} of ${checks.length}`;
  const run = (
    <>
      {receipt.system} (<time dateTime={receipt.date}>{formatDate(receipt.date)}</time>)
    </>
  );

  if (compact)
    return (
      <details className="outside-replay" key={phaseId}>
        <summary>Outside replay · {count} verified</summary>
        <p className="fine">
          The replay on {run} matched the earlier Linux and fresh macOS runs on all substantive
          fields. It required no new model inference.
        </p>
        <Checks checks={checks} />
        <a href="#replicate">View all outside replay checks</a>
      </details>
    );

  return (
    <section className="panel outside-replay" aria-labelledby="outside-replay-title">
      <div className="panel-head">
        <h2 id="outside-replay-title">Outside replay of Phases 20–26</h2>
        <p>
          <strong>{count} checks verified</strong> on {run}. All substantive fields matched the
          earlier Linux run and a fresh macOS run.
        </p>
        <p>
          The replay checked saved evidence with no new model inference. It does not establish
          independent replication. The raw outside logs remain private.
        </p>
      </div>
      <details>
        <summary>Checks and SHA-256 roots</summary>
        <Checks checks={checks} openPhase={openPhase} />
      </details>
    </section>
  );
}
