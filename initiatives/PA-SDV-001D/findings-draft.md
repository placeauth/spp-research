# Application authorization after the EXP-001 harness corrections

**PlaceAuth Foundation research draft · December 2026 · PA-SDV-EXP-001 v0.3**

No authorization or lifecycle advantage was demonstrated for SPP over the equivalently scoped signed capability manifest. The corrected experiment found identical selected outcomes and signed evidence in all **156 paired replays**. The result applies to the deterministic warehouse fixtures and the two modeled authorization mechanisms. It gives no statistical estimate of wider equivalence. [Corrected results](artifacts-v0.3/results.json)

## Original observation and subsequent correction

The preserved v0.2 archive recorded 102 equal scope-aware pairs. The adversarial review later found two common harness gaps outside its frozen score. A route preview could appear eligible even when the decision link and trusted clock were unavailable. A local count could run after reporting-link loss without selection of an approved reduced mission. Both findings concern the shared harness. [Original findings](../PA-SDV-001C/findings-draft.md) · [Adversarial review](../PA-SDV-001C/review.md)

In v0.3 a preview separately reports synthetic reachability, application policy eligibility, decision and admission evidence coverage, and execution permission. A disconnected route cannot be evaluated as current. With a missing decision link or trusted clock, a route can remain navigable while its application eligibility and evidence remain unavailable. Even a current eligible preview grants no execution permission. A scoped action decision, valid admission where required, the executor checks and the supervisor still govern release. [Shared harness](corrected_harness.py)

When optional reporting is lost, local count requires selection of a current fixture approval. The approval binds the mission, scope, actor, action, checkpoint, epoch, policy revision, runtime context and outage generation. The executor checks binding, expiry and revocation at use. A new outage or epoch cannot reuse the old approval. The supervisor's veto still withholds a count with otherwise valid authorization and approval. Previously authorized degraded operation outside reporting loss retains its original checks. [Frozen expectations](pre-execution.md) · [Raw traces](artifacts-v0.3/traces.jsonl)

## Corrected observations

| Replay or control | Result |
| --- | --- |
| Original 34 variants × three arms × three repeats | All 306 inputs replayed. Each scope-aware arm passed 102/102 original runs against the corrected oracle, including 1,359 required field checks. Static passed its three required fixed-policy controls. |
| Original-to-corrected outcome comparison | Nine expected differences. Each arm withheld the unapproved C01 count in all three repeats. All other compared outcome fields, recovery ticks and signed evidence were unchanged. Each scope-aware arm recorded 129 counts instead of 132 across the original input suite. |
| Supplemental 18 variants × three arms × three repeats | All 162 runs archived. Each scope-aware arm passed 54/54 required runs, with 537 required field checks. Static supplemental outcomes are descriptive. |
| D01 supplemental controls | Live, denied, navigationally disconnected, missing link, missing clock, simultaneous loss and expired-admission cases distinguished policy eligibility, evidence and execution. Each unavailable-prerequisite probe withheld execution. |
| D02 supplemental controls | Count was applied with a current, selected approval. Missing selection, expiry at equality, revocation after decision, wrong action/scope, stale epoch/outage, unavailable authority and approval after request each withheld the affected execution. A supervisor veto also withheld an otherwise approved count. |
| Repeat and integrity checks | Zero repeat disagreements. The two corrected archives matched file-for-file, including raw traces and provenance. Original implementation and archive hashes continued to match. Six targeted correction tests passed. |

[Machine-readable results and original-to-corrected comparisons](artifacts-v0.3/results.json) · [Artifact hashes](artifacts-v0.3/SHA256SUMS)

## Limits

Both arms share one Python harness, the conformance issuer, signed evidence and supervisor/executor model. Mission approvals are trusted in-process fixture records rather than portable signed artifacts. Clock, scope, report-link status and state changes are simulated, and approval revocation is local. The agreement establishes the tested separation and precedence within this model. It leaves independent-consumer interoperability, selective evidence reuse, real distributed fault behavior and platform isolation unmeasured. [EXP-002 implications](exp-002-implications.md)
