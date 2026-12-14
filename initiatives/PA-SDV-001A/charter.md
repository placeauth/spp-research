# PA-SDV-001A — Software-Defined Autonomous Systems Research

**Status** Proposed Foundation research, for owner review · **Date** 2026-12-14 UTC

## Objectives

Determine whether application-level decisions and conformance evidence remain interpretable and usable as a synthetic autonomous mission crosses software-defined domains and survives faults or changes. Measure any incremental benefit of the Spatial Policy Protocol (SPP) against simpler controls and a capability-matched authorization design. Produce traceable evidence about when authority to act survives a transition, when it must be evaluated again, and whether a separate simulated executor actually applies the result. This extends the Foundation's proposed inventory-mission research into heterogeneous domains. [Foundation research agenda](https://github.com/placeauth/spp-research/blob/84d17e81dd718c60da5b053b4bbc9c40a2e735f3/RESEARCH-AGENDA.md)

## Questions and hypotheses

| ID | Research question | Falsifiable hypothesis |
| --- | --- | --- |
| H1 | Can authorized work be distinguished from stale authority and observed execution across changes? | In the bounded PA-SDV-EXP-001 replay, the SPP arm and the capability-matched arm match every preregistered application-gate and executor outcome, including the exact expiry boundary and recovery ordering. One contradictory determinate trace falsifies the hypothesis for the affected arm. |
| H2 | Does governed-scope policy improve plan evaluation when the same task takes different routes? | Holding mission, subject, and requested behavior fixed, altering only the route changes the admissible action set when a step enters a restricted scope. Both scope-aware arms distinguish the two routes and permit restricted continuation only after the exact restriction is applied. Wrong scope, unknown scope accepted, or restricted behavior observed falsifies this prediction. |
| H3 | Does SPP add value after matching the competing design's trust, lifecycle, and enforcement controls? | With a second independently authored consumer, the SPP arm yields the same correct scoped outcomes and improves at least one of two measures without worsening the other. Count consumer-specific policy mapping rules and unexplained outcome disagreements. Parity or a regression fails to support the hypothesis. Missing second-consumer evidence leaves it untested. |
| H4 | When can simpler authorization be sufficient? | In the single-scope, fixed-build, connected control, the static role/action table matches the SPP arm on every required gate and execution outcome, with no additional policy mapping rules. Any SPP-only discrimination required by that control or lower SPP mapping count falsifies this prediction. |

## Scope and exclusions

- One synthetic inventory mission with named physical scopes, application decisions for data collection and reporting, and one deliberately simplified model of heterogeneous domains. Cover revalidation, restricted behavior, fault/recovery, and independently observable simulated enforcement.
- Treat Space Grade Linux RFC-0001 as an external draft that motivates architectural questions. This is a PlaceAuth Foundation initiative. The public discussion records a scope question, with no endorsement, collaboration, integration, or adoption asserted. [RFC discussion](https://github.com/space-grade-linux/TSC/pull/1)
- Keep operating-system and hardware isolation, device interfaces, real-time scheduling, flight-critical control, safety design and validation, aerospace qualification, certification, and flight readiness outside the research claims. Platform isolation and safety appear as independent boundaries and simulated inputs. Ground systems, actual vehicle operations, and standards changes are excluded.
- Use the existing Foundation repositories, fixtures, and experimental infrastructure. This assignment is documentation and source review. Execution and independent reproduction are later research stages subject to review. Preserve published SPP 0.1 semantics. Experiment-specific state, behavior, and labels have research status. [SPP 0.1](https://github.com/placeauth/spatial-policy-protocol/blob/b0908af62d842ae7155356553e371573c1e89197/spec/SPP-0.1.md)

## Alternatives and expected contribution

Compare a local role/action table and an application-owned, signed capability manifest with equivalent context binding and lifecycle checks. A single fixed deployment with static permissions, or a fleet that already shares an equivalent policy and lifecycle contract, may gain nothing material from SPP. Use an observable outcome or a measurable reduction in mapping work as the test of benefit. Attribute parity with an equivalent design to the shared controls where warranted. The existing native and OPA/Rego comparison is a bounded precedent for comparing evaluator implementations using the same inputs. [Core Profile experiment](https://github.com/placeauth/spatial-policy-protocol/blob/b0908af62d842ae7155356553e371573c1e89197/experiments/core-profile/README.md)

The intended contribution to open autonomy research is a reproducible comparison of application authorization through domain changes, a portable scenario and trace contract for independent comparison, and a record of counterexamples and negative results. Foundation review governs any later release.
