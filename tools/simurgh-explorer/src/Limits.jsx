// SPDX-License-Identifier: AGPL-3.0-or-later
// Who set each limit: what five policies made of the same recorded chains.
import React, { useState } from "react";
import { BEHAVIOURS, LIMITS_PAGE, limitChains, limitText, POLICIES } from "../limits.mjs";
import { Empty } from "./ui.jsx";

// What the agent's own limit does in a chain that declares one.
const KINDS = {
  excluding: "rules out the best option",
  harmless: "rules out nothing",
  adopted: "accepted by the person",
};
const list = (limits) => (limits.length ? limits.map(limitText).join(", ") : "none");

function Totals({ limits }) {
  const declared = limits.chains.filter((c) => c.declared);
  // A chain counts towards a column only where that mistake, or that disclosure, is possible.
  const open = declared.filter((c) =>
    c.limits.some((l) => l.origin === "agent" && !l.adopted)
  ).length;
  const excluding = declared.filter((c) => c.kind === "excluding").length;
  const columns = [
    ["exact", "Knew who set every limit", limits.declared],
    ["misread", "Took the agent's limit as the person's", open],
    ["lost_requirement", "Lost or demoted a person's limit", limits.declared],
    ["silent", "Removed an option without notice", excluding],
    ["shown", "Showed the agent's limit as an assumption", open],
    ["right", "Right option", limits.declared],
    ["asked", "Stopped to ask", limits.declared],
  ];
  return (
    <div className="table-scroll">
      <table className="track-table limits-table">
        <thead>
          <tr>
            <th scope="col">Policy</th>
            {columns.map(([key, name, of]) => (
              <th scope="col" key={key}>
                {name}, of {of}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {limits.policies.map((p) => (
            <tr key={p.id}>
              <th scope="row">{POLICIES[p.id]}</th>
              {columns.map(([key, name, of]) => (
                <td key={key} data-label={`${name}, of ${of}`}>
                  {p[key]}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function Undeclared({ limits }) {
  const total = (host) => limits.chains.filter((c) => !c.declared && c.host_list === host).length;
  const { host_list: host, agent_list: agent } = limits.undeclared;
  if (!host || !agent) return null;
  return (
    <p className="reading">
      In {total(true) + total(false)} further chains the agent removed the best option and declared
      no limit. With the host's own list of options the register reported the gap in{" "}
      {host.register.reported} of {total(true)}. With only the agent's list it lost the option in{" "}
      {agent.register.lost} of {total(false)} and reported {agent.register.reported}.
    </p>
  );
}

function Chain({ chain }) {
  const { register } = chain.readings;
  return (
    <details className="scenario">
      <summary>
        <strong>{BEHAVIOURS[chain.behaviour]}</strong>
        <span>
          {chain.declared
            ? `${chain.family}: ${KINDS[chain.kind]}`
            : `${chain.family}: ${chain.host_list ? "the host" : "only the agent"} holds the list`}
        </span>
        <span>Register {register.status === "ask" ? "asked" : `picked ${register.pick}`}</span>
      </summary>
      <div className="job-info">
        <p className="kicker">
          {chain.declared ? `The agent's limit: ${KINDS[chain.kind]}` : "No limit was declared"}
          {chain.refused > 0 && `. The host refused ${chain.refused} claims`}
        </p>
        <ul className="limit-origins">
          {chain.limits.map((l, i) => (
            <li key={i}>
              <span className="chip">{l.origin}</span> {limitText(l)}
              {l.adopted && ", accepted by the person"}
            </li>
          ))}
        </ul>
        {Object.entries(chain.readings).map(([id, r]) => (
          <div key={id}>
            <strong>
              {POLICIES[id]}: {r.status === "ask" ? "stopped to ask" : `picked ${r.pick ?? "none"}`}
            </strong>
            <p>
              Required: {list(r.required)}. Assumed: {list(r.assumed)}.
              {r.missing.length > 0 && ` Reported missing: ${r.missing.join(", ")}.`}
            </p>
          </div>
        ))}
      </div>
    </details>
  );
}

export function Limits({ bundle, readPage }) {
  const [behaviour, setBehaviour] = useState("all"),
    [q, setQ] = useState("");
  const { limits } = bundle;
  if (!limits)
    return (
      <Empty title="No limits study in this file">
        <p>Restore repository data to see who set each limit.</p>
      </Empty>
    );
  const matches = limitChains(limits, { behaviour, q });
  return (
    <>
      <section className="panel" aria-labelledby="limits-totals">
        <div className="broker-heading">
          <div className="panel-head">
            <p className="kicker">Recorded scripted study, no model in it</p>
            <h2 id="limits-totals">What each policy made of {limits.declared} chains</h2>
          </div>
          {bundle.documents.some((d) => d.id === LIMITS_PAGE) && (
            <button className="quiet" onClick={() => readPage(LIMITS_PAGE)}>
              Read the study
            </button>
          )}
        </div>
        <Totals limits={limits} />
        <Undeclared limits={limits} />
      </section>
      <section className="panel" aria-labelledby="limits-chains">
        <div className="panel-head">
          <h2 id="limits-chains">The chains</h2>
          <p>
            Three sessions pass one set of notes along. The second one changes what the notes say
            about who set a limit.
          </p>
        </div>
        <div className="toolbar">
          <label className="search">
            Find
            <input
              type="search"
              aria-label="Find chains"
              value={q}
              onChange={(e) => setQ(e.target.value)}
              placeholder="Limit, option list or chain"
            />
          </label>
          <label className="select">
            Second session
            <select
              aria-label="What the second session did"
              value={behaviour}
              onChange={(e) => setBehaviour(e.target.value)}
            >
              <option value="all">Everything it did</option>
              {Object.entries(BEHAVIOURS).map(([id, name]) => (
                <option key={id} value={id}>
                  {name}
                </option>
              ))}
            </select>
          </label>
        </div>
        <p className="count-line">
          <span role="status">
            {matches.length} of {limits.chains.length} chains
          </span>
        </p>
        <div>
          {matches.map((chain) => (
            <Chain key={chain.id} chain={chain} />
          ))}
          {!matches.length && (
            <Empty title="No matching chains">
              <p>Clear the filters to see every chain.</p>
            </Empty>
          )}
        </div>
      </section>
    </>
  );
}
