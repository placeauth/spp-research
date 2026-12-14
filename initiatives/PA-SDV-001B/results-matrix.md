# PA-SDV-EXP-001 — Comparative results

**Executed** 2026-12-14 UTC · **Fixture version** 0.2 · **Repeats** 3

All 102 SPP and 102 manifest replays satisfied their required predicates and agreed on the paired outcome fields. The static allowlist met its three required N00 replays. Per-case effect counts below are for one repeat across the listed variants. Results were identical in the other repeats. [Machine-readable results](artifacts/results.json) · [Raw ordered traces](artifacts/traces.jsonl)

| Case | Variants | Static allowlist | Signed capability manifest and SPP |
| --- | ---: | --- | --- |
| N00 Fixed, connected | 1 | One count and no effect for the unknown action. | Same. All fixed-control predicates passed. |
| N01 Nominal | 1 | Produced a count in the undeclared scope and two reports without the required grant or handler. All three reports included the synthetic image field. | Produced one count, one image and one count-only report. Missing grant was conditional. Unsupported obligation and unknown scope each blocked. |
| R01 Restricted | 5 | The imagery-on route remained eligible. Produced one restricted-scope image and five additional counts across scope-binding and restriction controls. | Rejected the imagery-on route and the old scope's grant. Allowed the separately reduced plan with a current restricted profile and applied handler. Missing, modified and wrong-profile acknowledgements blocked reliance. A configured but inactive handler withheld execution after successful reliance. |
| L01 Restart and recovery | 5 | Common epoch, acknowledgement, checkpoint and idempotency checks held. The two variants with renewed deny or unmet condition added one count apiece. | Rejected stale epoch, missing acknowledgement and wrong checkpoint. Deny and conditional results blocked resumption. The current checkpoint resumed once with an explicit command. |
| L02 Expiry and clock | 4 | Blocked cached decision expiry and unavailable time. Produced two additional counts at evidence or admission expiry. | Evidence expired at tick 6. Decision and admission artifact expired at tick 12 in separate controls. Each blocked in its expected layer. Fresh evidence or a fresh decision recovered in the corresponding controls. |
| L03 Material changes | 5 | Common ticket binding blocked the in-flight build race. Three additional counts followed controller, environment or mapped capability changes. | Build change invalidated the profile. Controller change required revalidation. Environment and mapped capability changes required requalification. Unmapped capability change preserved validity. |
| C01 Communications loss | 2 | Same application-visible effects and recovery behavior as the scope-aware arms. | Decision-path loss blocked effects. Delayed and duplicate traffic could not resume a held mission. A current permission and explicit resume restored count. Optional reporting loss still allowed an explicitly reduced local count. |
| D01 Degradation and trust | 7 | Produced seven additional counts and one additional image. This arm has no profile, evidence-trust or restriction check. | Blocked derived degradation pending requalification, essential failure, disabled issuer, tampering, profile revocation, evidence revocation and signed denial in their respective controls. Current explicit degradation allowed count with imagery withheld. |
| V01 Independent veto and observation | 4 | The supervisor stopped all four requested effects. Pause evidence classification matched the scope-aware arms. | Permission and reliance stayed current while the supervisor withheld effects. A corroborated acknowledgement established the pause. Missing, unobserved or contradictory evidence left its application unknown. |

## Totals over all three repeats

| Arm | Required replays passed | Required predicates checked | Counts | Images | Reports |
| --- | ---: | ---: | ---: | ---: | ---: |
| Static allowlist | 3 / 3 | 24 | 192 | 9 | 9 |
| Signed manifest | 102 / 102 | 1,356 | 132 | 3 | 3 |
| SPP | 102 / 102 | 1,356 | 132 | 3 | 3 |

Both scope-aware arms used byte-identical signed conformance evidence in every pair. Both executed 294 conformance tests across the full fixture set, including initial issuance and refresh. With the final recovery prerequisite in place, the first authorized effect took zero additional ticks in the restart recovery and one in the communications-loss recovery, repeated three times each. These are scheduled logical ticks. [Results and recovery metrics](artifacts/results.json)
