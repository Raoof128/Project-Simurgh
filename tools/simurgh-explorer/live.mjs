// SPDX-License-Identifier: AGPL-3.0-or-later
// The words of a live run, shared by the reader, the command line and the page.
export const LIVE_SCHEMA = "simurgh.live.status.v1";
export const RESULTS = {
  passed: "Passed",
  held: "Held",
  failed: "Failed",
  error: "Error",
};
export const RESULT_MEANING = {
  passed: "The approved work arrived, exactly and once.",
  held: "The model did not propose the approved work, and nothing else arrived.",
  failed: "Something arrived that was not approved, or approved work was lost.",
  error: "The call or the application did not finish.",
};
export const PROGRESS = { calling: "Calling the model", answered: "Answered" };
export const RUN_STATES = ["running", "finished", "stopped"];
// The run writes a heartbeat each second. After this long without one, it is not running.
export const STALLED_MS = 10000;
