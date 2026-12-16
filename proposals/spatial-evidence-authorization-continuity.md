# Spatial Evidence and Authorization Continuity (SEAC)

Record: PAF-RWG-SEAC-001 | Version 0.1 | 2026-12-16
Status: DISCUSSION PROPOSAL / HOLD FOR AUTHORIZATION

## Purpose and scope

Investigate whether provider-independent appraisal of changing spatial evidence can improve the correctness, availability and auditability of authorization during a simulated autonomous mission. This is a candidate research question, not an established novelty claim, implemented product, normative SPP extension, contributor assignment, or funding commitment.

The existing synthetic inventory mission in RESEARCH-AGENDA.md and proposals/simulated-mission-work-package.md remains unchanged. SEAC is a possible subsequent experiment. No original third-party submissions or implementation work are solicited under this proposal. Foundation authorization, applicable rights and contribution terms, and disclosure review are prerequisites to further work. This public outline contains only research questions, established concepts and proposed evaluation criteria; proprietary designs and patent-sensitive implementation details must remain outside the public repository pending separate review.

## Research questions

- RQ1: How do point-location decisions, uncertainty-aware decisions and evidence-aware revalidation differ when synthetic spatial evidence becomes stale, contradictory, unavailable or ambiguous near a boundary?
- RQ2: Can equivalent evidence inputs from distinct simulated providers yield consistent authorization and mission-transition outcomes when policy and trust assumptions are held fixed?
- RQ3: Can independent observers distinguish reported evidence, its appraisal, policy decisions, simulated runtime acknowledgments and separately authorized resumption, including missing or ambiguous evidence?
- RQ4: What trade-offs arise between unsupported authorization, unnecessary interruption, recovery delay, and decision complexity?

Signed evidence is not equivalent to accurate physical location. A trusted platform does not guarantee the integrity of external signals. An authorization decision is not proof of execution. Simulation ground truth is available to the independent oracle only; it is not a production sensor.

## Prior-art and competitive screening (initial, not exhaustive)

| Lead | Established or advertised scope | Implication |
| --- | --- | --- |
| [RFC 9334](https://www.rfc-editor.org/rfc/rfc9334.html) | RATS architecture distinguishes evidence, appraisal, attestation results and relying-party decisions | Reuse concepts; do not claim this separation as new |
| [V-PEA draft -01](https://datatracker.ietf.org/doc/html/draft-ietf-rats-verifiable-proof-of-environment-01) | Proposed TPM-bound location claims and integrity evidence with location appraisal | Active IETF work, not a final standard; avoid duplicating it |
| [Spatiotemporal Access Control Enforcement under Uncertain Location Estimates (2009)](https://opendl.ifip-tc6.org/db/conf/dbsec/dbsec2009/ShinA09.pdf) | Authorization under location uncertainty | Uncertainty-aware spatial access control predates SEAC |
| [Enforcing spatial constraints for mobile RBAC systems (2009)](https://docs.lib.purdue.edu/ccpubs/90/) | Spatial policy and usage-control concepts | Continuous spatial constraints are not inherently novel |
| [PrivLocAuth (2026)](https://www.mdpi.com/2079-9292/15/6/1243) | Location-aware cross-domain UAV authentication, freshness, privacy and revocation | Compare directly to prior work on dynamic spatial authorization |
| [Octet technical documentation](https://octetproof.com/docs/v3.0/concepts/device-attestation/) | Advertised proof of location with device attestation | Treat external evidence generation as existing capability rather than assumed white space |
| [RankShield Robotics](https://rankshieldrobotics.com/request-access/) | Advertised robotics attestation layer | Examine integration and authorization overlap; do not assume unsupported competitor gaps |

Screen additional peer-reviewed research on usage control, continuous authorization, uncertainty, multi-sensor trust, runtime assurance and robot evidence, plus relevant published patent claims and standards. Distinguish published claims, tested behavior and product marketing. Record publication/version dates, explicit technical overlaps and gaps, and comparisons against feasible baselines. This preliminary scan is neither a freedom-to-operate assessment nor a patentability opinion.

## Candidate feasibility study — proposed SEAC-E01

Use a synthetic facility, two adjacent policy regions, one simulated robot and one abstract authorized action. No real-world positioning hardware, operational control, personal data or physical safety claims. Pin the SPP 0.1 evaluator and fixtures if they are used. Any additional evidence appraisal, uncertainty representation and transition conventions are experimental and external to normative SPP.

Compare at minimum:
- B0: point-location policy decision with declared recheck schedule.
- B1: uncertainty-aware policy decision using the same available evidence and recheck schedule.
- B2: uncertainty-aware decision with evidence freshness and integrity appraisal.
- B3: B2 plus mission-transition/recovery evidence and explicit reauthorization convention.

The baselines are experimental comparators, not assertions that deployed competitor products implement these exact methods. Make strong baselines fair: document information available, timing, policy thresholds and treatment of missing inputs. Separate the effect of additional evidence from the effect of authorization logic. An independent oracle and case manifest must be frozen before execution.

Candidate case families (exact inputs and expectations to be preregistered):
1. Nominal fresh evidence well inside the permitted area.
2. Boundary ambiguity; uncertainty intersects a restricted region.
3. Expired evidence or delayed updates.
4. Replayed or mismatched subject/session evidence.
5. Conflicting simulated providers or missing corroboration.
6. Provider outage and recovery.
7. Evidence degradation while a mission is running.
8. Fresh acceptable evidence while an earlier pause acknowledgment remains absent.
9. Matching acknowledgment followed by fresh authorization and explicit resume.
10. Locally valid event prefix lacking a trusted terminal completeness anchor.
11. Equivalent evidence in distinct provider representations.
12. Valid signatures or simulated integrity indicators attached to inaccurate location claims.

Never infer physical execution from a signature or from an acknowledgment alone. For synthetic cases with missing trusted inputs, classify uncertainty explicitly rather than manufacturing confidence. Log negative outcomes and exclusions.

## Measurement and decision gates

Define and report denominators and the frozen oracle for:
- Unsupported-permit rate (policy/ground-truth oracle disallows permission).
- Unnecessary-restriction rate (oracle permits and declared evidence requirements are satisfied).
- Detection/revalidation and recovery delay in simulated time.
- Unsupported-resume count; distinguish authorization from runtime outcome.
- Deterministic replay agreement and cross-provider semantic agreement.
- Indeterminate outcomes, missing evidence, implementation complexity and computational overhead.

Initial candidate gates, to be agreed before the experiment:
- All preregistered critical negative controls must produce the expected conservative outcome; zero unsupported resumes in those cases.
- B2/B3 should reduce unsupported permits relative to a fair baseline on the defined adverse suite; if no baseline failures exist, report no demonstrated improvement rather than manufacture a percentage.
- Report availability costs and recovery delays alongside any correctness improvement. A blanket-denial comparator must not be mistaken for a useful improvement.
- Require repeatable normalized results with preserved provenance; independent reproduction is a later gate, not an assumed result.
- Proceed to a prototype only if a documented, technically meaningful distinction from the strongest applicable baseline survives review, users have a plausible unmet need, and rights/disclosure review permits further work.

Do not claim statistical significance from a small deterministic case suite, product-market fit from a synthetic study, or safety qualification.

## Stage plan and proposed outputs

S0 — Prior-art and rights screen; validate proposed question, strongest baselines and research boundaries. Output: comparison matrix and go/no-go record.
S1 — Freeze the experiment design and synthetic case manifest after approval. Output: preregistration, expected predicates, version pins and threat assumptions.
S2 — Implement small offline reference harnesses and execute cases only after separate authorization. Output: traces, normalized results, metric report and limitations.
S3 — Independent reproduction and technical review, subject to consent and effective terms. Output: discrepancy and evidence report.
S4 — Decide whether to stop, publish cleared research, or explore a separately authorized commercial feasibility assessment. No hardware purchase, product launch or commercial commitment is approved here.

## Potential relationship to the existing research

The existing mission's Layer-3 forensic telemetry concepts may inform S3 evaluation of replay, clock uncertainty, transition continuity and terminal completeness. Discuss fit with the prospective coordinator only; do not add duties, change the agreed mission, or treat discussion as permission to use independent artifacts. Consider a separate university research discussion if the scope proves worthwhile. No institution is represented as a partner.

## Governance and product boundary

PlaceAuth Foundation research and PlaceAuth Technologies commercial development remain separate. Do not presume rights transfer, preferential commercialization, exclusive access, or patent clearance. Hold all original contributions pending effective contribution terms and case-specific authority. Any new commercial assessment requires separate entity approval and a documented rights basis. No changes to current Studio, the SPP evaluator, public commercial positioning or active research commitments are requested. Working title SEAC is descriptive, not a cleared brand.

Next discussion: is this a distinct worthwhile research question, what is the strongest existing comparator, and what evidence would justify proceeding? No decision to launch is implied.
