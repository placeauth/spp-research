# PA-SDV-EXP-001 v0.3 — Frozen correction expectations

**Recorded before corrected execution** 2026-12-14 UTC · **Baseline** `84d17e81dd718c60da5b053b4bbc9c40a2e735f3`

Use the same pinned reference authorization and evidence components, the same fixture identities and the same logical clock for the SPP and manifest arms. Apply the corrections in the shared simulation layer, including the static control. Preserve the original EXP-001 v0.2 implementation, inputs, oracle and archive. Run every original input unchanged with the existing repeat count. Freeze one expected behavioral correction to that oracle. The C01 `reporting_only_loss/local` step must withhold the count because the original input previews a route without approving or selecting a reduced mission. Its supplemental positive control adds both operations. [Original fixtures](../PA-SDV-001B/fixtures.v0.2.json) · [Review](../PA-SDV-001C/review.md)

## D01 — Current route eligibility

The declared navigation graph models reachability independently of authorization. A route can be navigable while its application eligibility is denied or unavailable. A disconnected route short-circuits application evaluation. A missing decision link or trusted clock yields unavailable application eligibility and no live policy observations. When prerequisites are available, record the result of each requested action and scope and the time and revision of those observations. An expired admission record cannot supply current admission evidence.

The preview returns four distinct facts: navigational feasibility, application policy eligibility, current policy and admission evidence coverage, and execution permission. `eligible` remains a candidate-planning flag. It requires feasible geometry, a current affirmative policy evaluation, and current admission for the active scope when one is required. Coverage is `partial` if that active-scope admission exists but other route scopes have not yet been qualified. Neither a full nor a partial candidate preview grants execution. Real execution still uses a current action decision, current admission where required, and the executor and supervisor checks.

## D02 — Reduced mission under reporting loss

In this bounded simulated mission, loss of optional reporting permits reduced local count only after an explicit local mission-authority approval and an explicit selection on a new request. The synthetic authority issues a named, time-limited count-only approval for the current mission, subject, physical scope, checkpoint, executor epoch, policy revision, runtime context and reporting-outage generation. Its issuance requires the modeled decision link and trusted clock. The executor checks the selected approval at use. Its inclusive/exclusive window is `issued <= tick < expires`. Revocation takes immediate effect in the local modeled repository and an approval cannot be reissued under the same identifier. Restoration, another outage, or restart invalidates reliance on the old binding. Previously issued decisions cannot retroactively select an approval. Current application authorization and admission still apply. The independent supervisor veto keeps precedence over every reduced dispatch.

Only optional reporting loss activates this additional contract. Existing explicitly authorized degraded profiles, transport handling and the scoped-policy outcomes elsewhere remain within their prior boundaries. The local authority and its records are synthetic trusted harness objects. The study does not assume a portable approval format, cross-process revocation, or physical isolation.

## Scoring before replay

Record exact expected fields for all supplemental scenarios, including both reconstructed review probes and positive and negative controls. The required oracle applies to SPP and the signed capability manifest in every supplemental scenario. The static arm remains a mandatory fixed-policy control, with dynamic outcomes retained for context. Compare type-strict fields and correlate observed effects with decisions and dispatches. Check pairwise outcome and signed-evidence equality. Compare original-to-corrected outcomes on matched original runs using authorization, lifecycle, dispatch, recovery and effect fields, allowing the preregistered C01 withholding. Separately report added observation fields and any differences outside the preregistered change.

[Frozen regression scenarios and expectations](regressions.v0.3.json)
