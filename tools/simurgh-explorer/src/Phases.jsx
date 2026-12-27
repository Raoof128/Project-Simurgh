// SPDX-License-Identifier: AGPL-3.0-or-later
// Every phase of the project: its pages, its sealed files and the commands that check them.
import React, { useState } from "react";
import { OutsideReplay } from "./OutsideReplay.jsx";
import { HOST_CHECK, queryPhases } from "../phases.mjs";
import { CheckButtons, CheckResult } from "./PackCheck.jsx";
import { CopyButton, Empty, formatDate, Rich, State } from "./ui.jsx";

const count = (n, one, many = `${one}s`) => `${n} ${n === 1 ? one : many}`;
const evidenceOf = (p) =>
  [
    count(p.pages.length, "page"),
    p.packs > 0 && count(p.packs, "lane pack"),
    p.seals.length > 0 && count(p.seals.length, "sealed file"),
    !p.packs && !p.seals.length && "no sealed file",
  ]
    .filter(Boolean)
    .join(", ");

// The approval at 944b45e3 applies only to these versions of the plan and review.
const reviewPages = [
  {
    id: "docs/research/visibility-phase-30/PROTOCOL.md",
    label: "Protocol",
    sha256: "e88f5bdd9254047efb0226b69f05c99dbe7909b0eebce084b4bb3fd07502972c",
  },
  {
    id: "docs/research/visibility-phase-30/GAUNTLET.md",
    label: "Design gauntlet",
    sha256: "d4afcf77bb5d85a2757155d3164ec512f1966216ab058e897343605f86b7c71d",
  },
  {
    id: "docs/research/visibility-phase-30/HUMAN.md",
    label: "Human review",
    sha256: "046bcda48ee8c77ec11f84b57bea0af777aaf2e75425ad0fc7ba08edf8e5c980",
  },
];

function VisibilityReview({ phase, documents, readPage }) {
  const matches = reviewPages.every(
    ({ id, sha256 }) =>
      phase.pages.includes(id) && documents.find((doc) => doc.id === id)?.sha256 === sha256
  );
  if (!matches) return null;
  return (
    <section id="visibility-review" aria-labelledby="visibility-title">
      <h3 id="visibility-title">
        Protocol <code>944b45e3</code> · Design review
      </h3>
      <div className="command-states">
        <State state="checked">Design review passed</State>
        <State state="owed">Counted study pending</State>
      </div>
      <p className="fine">
        Approval covers offline prototyping only. The 36-job human pilot is pending.
      </p>
      <p className="fine">24 METR requirements · 4 Met · 18 Not met · 2 Not relevant</p>
      <div className="row-actions">
        {reviewPages.map(({ id, label }) => (
          <button key={id} onClick={() => readPage(id)}>
            {label}
          </button>
        ))}
      </div>
    </section>
  );
}

function Inspector({ phase, local, openPhase, bundle, names, go, readPage, notify, checking }) {
  const titleOf = (id) => bundle.documents.find((d) => d.id === id)?.title;
  return (
    <aside className="inspector" aria-label="Selected phase" id="phase-inspector">
      <button
        className="quiet narrow-only"
        onClick={() => globalThis.document?.querySelector(".phase-list")?.scrollIntoView?.()}
      >
        Back to the list of phases
      </button>
      <p className="kicker">
        Phase {phase.id}, {formatDate(phase.date)}
      </p>
      <h2>
        <Rich text={phase.title} />
      </h2>
      <p className="reading">
        <Rich text={phase.summary} />
      </p>
      {phase.views.length > 0 && (
        <div className="row-actions">
          {phase.views
            .filter((view) => local || view !== "live")
            .map((view) => (
              <button key={view} onClick={() => go(view)}>
                Open {names[view]}
              </button>
            ))}
        </div>
      )}

      {local && phase.id === "30" && (
        <VisibilityReview phase={phase} documents={bundle.documents} readPage={readPage} />
      )}
      <OutsideReplay local={local} phaseId={phase.id} openPhase={openPhase} />
      <h3>Sealed files</h3>
      {phase.packs > 0 && (
        <p className="muted">
          This phase keeps {count(phase.packs, "pack")} in its lanes. Each is checked from its lane.
        </p>
      )}
      {!phase.packs && !phase.seals.length && (
        <p className="muted">
          This phase committed no file with a root. Its pages are the record of what was done.
        </p>
      )}
      {phase.seals.map((seal) => (
        <section className="seal" key={seal.id} aria-label={seal.path}>
          <p className="hash">
            <code>{seal.path}</code>
          </p>
          <p className="hash">
            <span className="label">Committed root</span> <code>{seal.root}</code>
          </p>
          <CheckResult check={checking.checks[seal.id]} what="phase" />
          <div className="row-actions">
            <CheckButtons
              lane={seal}
              canFetch={checking.canFetch}
              onCheck={checking.check}
              onFile={checking.file}
            />
          </div>
        </section>
      ))}

      {phase.commands.length > 0 && (
        <>
          <h3>Check it</h3>
          {phase.commands.map((command) => (
            <div className="phase-command" key={command}>
              <pre className="command" tabIndex="0">
                {command}
              </pre>
              <CopyButton text={command} label="Copy command" onCopied={notify} />
            </div>
          ))}
          <p className="muted">
            Run from the repository root. Several replays need Python 3.12 on Linux x86_64. This
            says what a host is missing: <code>{HOST_CHECK}</code>
          </p>
        </>
      )}

      <h3>Pages</h3>
      <ul className="page-list">
        {phase.pages.map((id) => (
          <li key={id}>
            {titleOf(id) ? (
              <button className="link" onClick={() => readPage(id)}>
                {titleOf(id)}
              </button>
            ) : (
              <span>Not in this file</span>
            )}
            <code>{id.replace(/^docs\/research\//, "")}</code>
          </li>
        ))}
      </ul>
    </aside>
  );
}

export function Phases({ bundle, selected, openPhase, ...rest }) {
  const [q, setQ] = useState("");
  if (!bundle.phases.length)
    return (
      <Empty title="No phases in this file">
        <p>Restore repository data to see every phase of the project.</p>
      </Empty>
    );
  const matches = queryPhases(bundle.phases, q),
    phase = bundle.phases.find((p) => p.id === selected);
  return (
    <>
      <div className="toolbar">
        <label className="search">
          <span>Search</span>
          <input
            type="search"
            aria-label="Search phases"
            value={q}
            onChange={(e) => setQ(e.target.value)}
            placeholder="Subject, file or command"
          />
        </label>
      </div>
      <p className="count-line">
        <span role="status">
          {matches.length} of {count(bundle.phases.length, "phase")}
        </span>
        <span className="muted">A date is the earliest one the phase's own front pages give.</span>
      </p>
      <div className="split library">
        <section className="results phase-list" aria-label="Phases">
          {matches.map((p) => (
            <button
              key={p.id}
              className={`result ${p === phase ? "selected" : ""}`}
              aria-pressed={p === phase}
              onClick={() => openPhase(p.id)}
            >
              <span className="kicker">
                Phase {p.id}, {formatDate(p.date)}
              </span>
              <strong>
                <Rich text={p.title} />
              </strong>
              <span className="snippet">{evidenceOf(p)}</span>
            </button>
          ))}
          {!matches.length && (
            <Empty title="No phase matches">
              <p>Try fewer words.</p>
            </Empty>
          )}
        </section>
        {phase ? (
          <Inspector key={phase.id} phase={phase} openPhase={openPhase} bundle={bundle} {...rest} />
        ) : (
          <aside className="inspector" aria-label="Selected phase" id="phase-inspector">
            <Empty title="Select a phase">
              <p>Its pages, sealed files and commands appear here.</p>
            </Empty>
          </aside>
        )}
      </div>
    </>
  );
}
