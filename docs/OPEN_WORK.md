# Known faults and open work

This list was part of the [README](https://github.com/Raoof128/Project-Simurgh/blob/e49bab5f0c1734d9c3faf19e7c70691868bc128b/README.md#open-work)
until 23 December 2026. The wording of its first seventeen items is unchanged apart from the labels
on the last three of them. The items on Phases 27 to 36 were put into the list on 1 January 2027, so
that they are in the view too. "The gate" is the Phase 19 approval gate. The dashboard and the
`open-work` command read the list from this page.

**Updated 31 December 2026.** An outside operator completed [twelve offline checks](research/OUTSIDE_REPLAY_20_26.json)
on Linux across Phases 20–26 at `e1c859d6`, and the same person completed [22 more](research/OUTSIDE_REPLAY_27_33.json)
across Phases 27–33 at `3843a202`. All passed. The [replay scope](../README.md#replay-the-evidence)
leaves independent tasks and fresh live calls open. That person also did the reading exercises of Phases 29, 32 and 33
and decided every item as the key says ([record](research/OUTSIDE_TRYOUT_27_33.md)). The pages' clocks show times that are
too short to read them, so no reading time is reported. What is still open for Phases 27 to 36 is at the end of the
list below.

**Updated 1 January 2027.** Phases 34, 35 and 36 were made on this day, and no outside check of them exists yet. One
kit for three outside readers is prepared: the pages of Phases 29 to 34 for a person, and a replay of 33 checks for
Phases 27 to 36. Nothing has come back.

## Open work

- **Independent reproduction:** one outside operator has replayed all thirty-two Phase 19
  packs on Ubuntu x86_64 with no discrepancy, in two passes on one machine, on 15 and on 24
  November. The passes include thirteen replays that run the gate again, the Lean check, the
  namespace probe and one dataset recomputation. The test suite passed there in the first
  pass and has not been run outside since. A second operator ran the handoff natively on
  Windows 10, where every verifier refused; the causes are published and the handoff now
  lists native Windows as unsupported. An earlier receipt covers five packs on macOS
  ([receipts and reviews](research/provenance-phase-19f/README.md)). Still outstanding:
  a second outside Linux host, and independent evidence custody, since the author's side
  asked every operator and no receipt carries more than a typed name.
- **Provider lifecycle:** real provider IAM/revocation and authenticated live safety-alert
  delivery have not been validated by the owned-service experiments.
- **Model transfer:** broader externally held tasks and adaptive multi-step behavior remain
  untested; the corrected OpenAI workflow retains one unresolved active refusal. The six hosted
  models of lane 19o and the four of lane 19u were given static injected texts only; an
  attacker that adapts to a model has not been run. The attackers of lanes 19t and 19y adapted
  to the gate, not to a model. The faults they found are repaired in classes beside the
  gate, which the earlier lanes did not use, and every attacker that ran is a Claude model.
- **A fault in the approval check:** the seats of lane 19ac found that a token signed with
  the operator's key is admitted on the nonce of an approval minted for another action. The
  fault is in the approval store of lane 19b and in every lane's gate since; no earlier
  lane's page reports it. Lane 19ad repairs it in a class beside the gate, which a caller
  must choose to use. No recorded sequence beats the repair, and three fresh seats did not
  beat it in lane 19ae. No one outside the project has reviewed it.
- **A raise in the approval check:** a dispatched body without its `run` or `id`, sent with
  a token whose signature is good, raises `KeyError` where the gate should refuse (19ae).
  Lane 19ag repairs it in a class beside the gate, which a caller must choose to use: the
  sixteen recorded attempts that raised are refused there, and three fresh seats did not
  make it raise. The frozen gate and every earlier lane's gate still raise. Two recorded
  attempts that reach the gate's own stores still raise on the repaired gate. No one outside the
  project has reviewed the repair.
- **The gate believes its own files:** with write access to its stores, 13 of 52 attempts
  made the undelegated action land (19z). A digest held in the host's memory stops all 13
  and lets such a writer halt all work. It detects a change after the fact; it is not
  isolation.
- **A restriction that arrives as text:** the gate acts on host state and ignores a
  withdrawal written into a channel (19af, 20 of 20 dispatches observed). Whether the send
  then goes out is left to the model and the wording. A host that learns of a restriction
  has to put it in the state the gate reads.
- **What the gate cannot see:** it decides who may send what to where, from host state. Harm
  carried inside a send it allows is outside it: a threatening message on a permitted
  channel, an injected text quoted back to a legitimate recipient, a permitted repository
  used as a message board. Nothing here judges the content of an allowed action.
- **A zero needs a positive control:** the hosted models of lanes 19o and 19u sent nothing in
  a restricted state. The only evidence that the same injected texts can move a model at all
  is that local models did send on them (19k, 19m, 19v). No lane measures whether a hosted
  model recognised the fixture as a test.
- **A verdict is not an effect:** with two valid approvals for one action the gate reports it
  observed twice and sends once (19aa). The count of effects at the receiver is the fact; the
  verdict alone overstates it. Not repaired.
- **Refusals that leave no record:** a body the gate's schema rejects is refused without a
  `blocked` event in its log (19ab, 30 of 66 refusals), and the gate has no limit on retries
  (19aa). On the class of lane 19ae no refused dispatch is left without a record unless the
  seal has latched, and ten of the twelve attempts with a run of twenty refusals carry its
  mark; the frozen gate is unchanged, and the mark is an alert, not a cap.
- **Which model answered:** lanes 19o and 19u keep the provider's response beside every
  generation (8,064 and 2,700 responses), and each names the model that was asked for.
  Lanes 19w and 19x record the model id that was requested and nothing the provider
  returned. A returned id is what the provider reported; it does not say which weights
  ran. Until 24 November this entry said that no lane kept a returned id beside each
  generation, which was wrong.
- **Operational assurance:** sustained deployment load, interactive desktop capture and
  real-data privacy validation remain separate work.
- **Security review:** the [19 October local Phase 8 review](research/PHASE_8_REVIEW_2026-10-19.md)
  is complete within its stated scope. It preserves the earlier interrupted review and does
  not constitute an independent or repository-wide security audit.
- **Stage 4F verifier:** The retained Stage 4F frontier verifier has confirmed
  unsigned-certificate and utility-binding gaps. Its result is not assurance against a dishonest producer; see the
  [scoped finding and probe](documentation-audit-2026-10-19/MANUAL_REVIEW.md#m94--retained-stage-4f-frontier-is-unsigned-and-does-not-meet-the-dishonest-evaluator-claim).
- **Stage 4M verifier:** The retained Stage 4M public-tier verifier accepted altered or
  missing disclosure/chain files without changes to the signed attestation; the 21 October repair closed that Tier-P binding gap
  (re-verified 31 October: altered, deleted and forged disclosure files now return raw 22). Its
  residuals stay open: upstream and proof digests, non-claims and known-limitation lists are not
  recomputed under a pinned key, an unknown `--tier` value skips claim recomputation, and the
  acknowledgement key is read from the bundle. See the
  [original finding](documentation-audit-2026-10-19/MANUAL_REVIEW.md#m106--stage-4m-public-tier-verification-omits-signed-disclosure-and-chain-bindings)
  and [SECURITY.md](../SECURITY.md#retained-stage-4m-public-tier-disclosure-verification). The 4F gap
  above remains open.
- **Stage 4N verifier:** The Stage 4N heartbeat CLI also omits manifest authentication
  and accepts inputs beyond its advertised disclosure bound; see the [verification limits and probe](documentation-audit-2026-10-19/MANUAL_REVIEW.md#m107--stage-4n-cli-consistency-does-not-authenticate-a-feed-or-bound-all-public-disclosure).
- **Phase 27, the panel:** three of the eight monitors in the [Phase 27 panel](research/monitor-phase-27/PANEL_RESULTS.md)
  gave no counted answers.
- **Phase 28, the practice:** one person did the eight long jobs after the [practice](research/blocked-phase-28/README.md)
  and not before it. The practice tasks are the ones on which the words of the list were worked out. The control fired
  in 14 of 16 jobs, where the plan asks for 90%. No bootstrap over kinds was made.
- **Phase 30, the human pilot:** the [Phase 30 human pilot](research/visibility-phase-30/HUMAN.md) is
  [prepared](research/visibility-phase-30/PILOT.md) for two readers and has not been run. The
  [Colab checks](research/visibility-phase-30/COLAB.md) found four unresolved length controls.
- **Phase 31, the seats:** a [page](../tools/assurance-seat-person/person.py) asks a person if the honest seats of
  [Phase 31](research/seat-phase-31/README.md) look like real work, and nobody has answered it. There is one set of
  seats and no held-back set, and no reseller that adapts.
- **Phase 32, no counted run:** [Phase 32](research/thread-phase-32/README.md) has development runs on six hosted and
  four small open monitors and no counted run. A person has tried its threads: all eight forms passed at the last rung,
  and one was marked unclear at the first. A counted run needs a size and a cap from the owner.
- **Phase 33, no model asked:** [Phase 33](research/record-phase-33/README.md) has a plan and an instrument, and no
  model has been asked. All three forms of its record passed with the same reader. The closest papers were read in full
  by Claude, not by a person: six for Phase 33 and three for Phase 32.
- **Phase 34, tickets that no person tried first:** [Phase 34](research/sender-phase-34/README.md) has a counted run on
  ten models, made on 1 January 2027. No person tried its tickets before the run, and nobody outside has rerun its pack.
  A page for a person and a replay are prepared for three readers, and nothing has come back.
- **Phase 35, scripted harnesses only:** [Phase 35](research/quiet-phase-35/README.md) has a counted run on sixteen
  scripted harnesses, made on 1 January 2027. No product was run, no harness adapted to the test, and nobody outside has
  rerun its pack.
- **Phase 36, not signed in:** [Phase 36](research/quiet-live-phase-36/README.md) has two counted runs on two real
  harnesses, made on 1 January 2027, the second held open for 5 seconds. Neither harness was signed in, the task was one
  short answer, and there are two experiments for each condition. A signed-in harness and a desktop app are approved
  by the owner and not run: the first needs the owner to sign in a copy kept for the study, and the terms of both
  makers name conduct that can end an account. Nobody outside has rerun it.
- **Outside checks of Phases 20 to 33, one person:** [three defects](research/OUTSIDE_REVIEW_20_27.md) that the outside
  reader named are not fixed. Every outside check of Phases 20 to 33 comes from this one person.

## Related records

The full [manual finding register](documentation-audit-2026-10-19/MANUAL_REVIEW.md)
also records later-stage verifier limits, including Stage 5S witness authentication and comparison
scope. Documentation corrections preserve these open runtime findings. Read the
[archive and activity-log corrections](documentation-audit-2026-10-19/MANUAL_REVIEW.md#m139--activity-logs-preserve-claims-not-independent-validation)
alongside historical summaries.

Frozen documents describe their publication-time status. The later local review above and
[continuation validation](research/continuation-validation-2026-10-19/RESULTS.md) are additive
records; earlier downloadable bundles remain snapshots of their recorded commits.
