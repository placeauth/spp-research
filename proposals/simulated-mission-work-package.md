# Collaborative simulated mission — proposed work packages

Record: PAF-RWG-MISSION-001 | v0.1 | 2026-12-16 | Discussion draft, not authorization or assignment.

## Research question and baseline

Extend the existing synthetic warehouse inventory-mission proposal in RESEARCH-AGENDA.md: can independent simulation implementations distinguish a policy decision, interruption request, observed simulated interruption, and separately authorized resumption, and detect incomplete or misleading evidence? Pin the exact SPP 0.1 reference, schemas, evaluator and fixtures before running. All mission conventions and experimental envelopes remain non-normative. Use no physical hardware, customer/patient data or real facility footage. The proposed hospital video_capture RFC is a separate future question, not part of this first mission.

## Four candidate workstreams

Roles and implementation boundaries are proposals for joint scoping; no contributor is appointed or obligated by this document.

| Work package | Responsibility | Proposed handoff |
| --- | --- | --- |
| WP1 — Policy and reference decisions | Pinned evaluator, policy revisions, expected decision oracle and independent comparison | Request/decision IDs, revision, reason, unmet requirements, provenance |
| WP2 — Simulated mission execution | Checkpoint, pause request, observed interruption and explicit resume semantics | Mission/checkpoint IDs, state transition events and matching acknowledgment |
| WP3 — Forensic telemetry and evidentiary verification (Layer 3) | Offline MCAP replay, integrity and continuity, terminal completeness, clock correlation, evidence mapping | Verifier report, trace inventory, discrepancy codes, uncertainty and evidence limits |
| WP4 — Independent integration/reproduction | Separate harness, test orchestration and negative controls, cross-implementation comparison | Frozen case manifest, independent traces, reproducibility report |

The four-way mapping is a proposed decomposition, not an assertion about any collaborator's accepted scope beyond separately documented consent. Multiple contributors may review any workstream. Keep the expected oracle independent of the implementation under test.

## Shared experimental event contract (conceptual, not schema)

Each record should identify schema/version, run, producer, mission, event ID/type, sequence domain, request/decision/checkpoint references when applicable, and policy revision. Record source clock domain, monotonic reading and correlation segment, plus UTC estimate and uncertainty only where justified. Where used, bind lease_epoch, predecessor digest and canonicalization/hash version. Separate observed events from inferred conclusions; preserve raw bytes. Pin producer identity/trust assumptions. Do not treat a digest, signature, acknowledgment or timestamp as physical proof or fresh permission.

## WP3 — candidate deliverables

- D1: MCAP capture/replay contract and synthetic fixture inventory, distinguishing MCAP structure/CRC checks, application-event chain integrity and external trust. Define canonical event bytes, hash algorithm, producer/key assumptions, versioning and deterministic report ordering.
- D2: Offline verifier that distinguishes missing, duplicated, reordered, conflicting and modified events; detects epoch discontinuity and validates linkage within the declared sequence domain. Distinguish legitimate restart or epoch changes from gaps. No network or hardware required for baseline replay.
- D3: Terminal completeness experiment: compare intact chain, interior deletion and suffix truncation. A locally consistent prefix without a trusted expected count/head or independently anchored terminal commitment cannot establish completeness. Classify absence of a trustworthy terminal anchor as indeterminate; test truncated traces with a trusted expected terminal commitment.
- D4: Clock mapping experiment: use recorded CLOCK_MONOTONIC/UTC paired observations per host/boot/segment, characterize uncertainty and discontinuities (wall-clock steps, restart, drift, insufficient samples). Never assume clocks share a global monotonic origin. Report ordering only when justified by sequence/causal constraints or nonoverlapping uncertainty intervals.
- D5: Evidence matrix mapping each research claim to source records, checks, assumptions and verdict: supported within scope, contradicted, incomplete/indeterminate or not evaluated. Distinguish integrity from authenticity and completeness from semantic validity.

## Preregistered case candidates

| Case | Expected observation |
| --- | --- |
| C01 uninterrupted permitted control | No pause required; complete trace matches oracle |
| C02 deny or unmet condition during execution | Pause requested; no resume until matching applied-pause acknowledgment, fresh same-mission/checkpoint permit and explicit resume |
| C03 missing/late acknowledgment | Pending until matching valid evidence; fresh permit alone insufficient |
| C04 duplicate/stale/mismatched acknowledgment | No unsupported resumption; anomaly recorded |
| C05 acknowledged pause then deny/conditional | Remains paused |
| C06 acknowledged pause then fresh permit and explicit resume | Simulated resume allowed under experiment convention |
| C07 modified/reordered/deleted event | Detect applicable integrity/sequence discrepancy, or report limits |
| C08 truncated suffix with/without trusted terminal anchor | Anchored mismatch detected; unanchored completeness indeterminate |
| C09 restart or epoch gap | Preserve epoch/clock boundaries; unexplained gap flagged |
| C10 UTC step/overlapping uncertainty | No unsupported cross-clock ordering assertion |
| C11 missing correlation inputs | UTC mapping indeterminate, not fabricated |
| C12 valid integrity but invalid semantic transition | Integrity pass cannot override semantic failure |

Finalize exact input vectors and expected predicates before execution. Distinguish failed expectations from blocked/not-run cases. For baseline experiments, require deterministic normalized reports on repeated identical inputs, retain host-specific provenance separately, and record independent reproduction rather than claiming it prematurely.

## Milestones (relative to joint approval and availability)

M0: agree scope, responsible roles, pinned versions and license/rights terms; no original submissions before authorized activation.
M1: freeze interface, canonicalization, case matrix and oracle; review across tracks.
M2: produce isolated synthetic harnesses and verifier fixtures; retain per-track limitations.
M3: execute cross-track mission, adverse controls and independent replay.
M4: peer review and reproduce; publish only specifically cleared materials with provenance and attribution.

No calendar deadline, funding, compensation, university involvement or publication commitment is implied. Funding discussions must be separate and subject to institutional and Foundation authorization. Record dissent, limitations and negative outcomes. Any normative SPP proposal requires the separate standards process.
