# Proposed research agenda

| Track | Initial question | Proposed output |
| --- | --- | --- |
| Independent Implementation and Conformance | Do independently developed implementations agree on selected published SPP 0.1 cases, and what explains any differences? | Versioned comparison against published fixtures, recording provenance, differences and limits. Additional probes remain experimental. |
| Authorization Transitions and Runtime Assurance | When authorization changes while work is running, how can an observer distinguish the policy decision, the requested interruption, and evidence that the simulated runtime applied it? | Transition traces and an analysis of missing, duplicate, delayed or conflicting evidence. |
| Persistent Missions and Simulation | Given a paused mission, when can a simulation resume from a saved checkpoint after a fresh authorization decision? | A reproducible synthetic mission and comparison of interruption and resumption behavior. |

## First collaborative experiment: interrupt and reauthorize an inventory mission

**Question.** Can independent simulation harnesses produce traces that distinguish authorization outcomes, runtime interruption acknowledgments and separately authorized resumption?

**Boundary.** Use a synthetic warehouse, one simulated robot and one inventory task. Pin the SPP 0.1 reference versions. Identify which policy checks use published semantics. All mission states, acknowledgments, identifiers and resumption rules below are experiment conventions. They imply no real equipment behavior or safety qualification.

**Procedure.** Begin with a permitted request and record a checkpoint once the mission is running. Change the test policy or context so the next decision denies the request or returns an unmet condition. The simulated controller requests a pause. The simulated runtime records when the pause is applied and emits an acknowledgment tied to the request and mission. Compare an uninterrupted control, a normal pause, and variants with late, missing, duplicate or stale acknowledgments. Inject a fresh permit while the pause acknowledgment is missing to test that the simulator keeps the interruption pending. Separately, test a valid acknowledgment followed by fresh deny, unmet condition, and permit decisions.

**Resumption rule for this experiment.** Keep the mission paused or pending until the trace contains a matching acknowledgment, a fresh permit for the same mission and checkpoint context, and an explicit resume action. A fresh authorization permits the simulated action under the experiment rules. The acknowledgment alone describes runtime evidence and grants no authority. Record ambiguous or mismatched cases separately.

**Evidence and review.** Capture event order, policy revision, request and mission IDs, checkpoint, decision and reason, pause request and outcome, acknowledgment, fresh decision, and resume action. Compare against a declared expected sequence. Report divergences and unobserved behavior. Invite volunteers to reproduce with independent harnesses once contribution terms are approved. If only one harness runs, label results as single-implementation observations.
