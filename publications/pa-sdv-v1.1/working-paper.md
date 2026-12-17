---
title: "Application Authorization Across Heterogeneous Computing Domains"
subtitle: "Comparative evidence for portable semantics and selective requalification"
author: "Braden Glasgow | PlaceAuth Foundation"
date: "17 December 2026 · Working paper · v1.1.1 · Not peer reviewed"
---

## Abstract

Autonomous workloads may remain technically capable of performing an operation after the authorization or evidence supporting that operation has become invalid. This distinction is pertinent to software-defined systems in which mission, autonomy, execution and supervision are separated into computing domains. We report two controlled simulation studies comparing Spatial Policy Protocol (SPP) mechanisms with signed capability manifests under matched trust, lifecycle and enforcement assumptions. In corrected PA-SDV-EXP-001 v0.3, SPP and an equivalently scoped manifest agreed in all 156 paired replays, including recovery, expiry, scope restrictions and reduced-mission approval. A fixed allowlist was sufficient in its fixed-policy control but produced additional simulated effects in dynamic cases in the original experiment. In PA-SDV-EXP-002 v0.1, separate internally developed Python and Node producer and consumer implementations exchanged signed artifacts under a common experimental wire contract. All 848 evaluations matched frozen expectations; under the supplied dependency model, both representations executed 60 rather than 192 synthetic tests in the localized-reuse cases, a 68.75% reduction, with identical release and execution outcomes. The completeness of that dependency model was not tested. Neither study demonstrated an incremental advantage for SPP over its matched manifest in the measured dimensions. The findings support investigating a mechanism-neutral application authorization boundary, explicit lifecycle bindings, evidence dependency semantics and independent supervisory enforcement. An external reproduction report describes replay of the supplied implementations on macOS arm64, with deterministic outputs reportedly matching the archived results and differences confined to environment provenance and associated checksums [18]. Independently authored implementations, production trust distribution and deployment-level assurance remain untested.

**Keywords:** application authorization; autonomous systems; software-defined vehicles; conformance evidence; interoperability; selective requalification; spatial policy.

## 1. Introduction

The Space Grade Linux RFC-0001 draft proposes an open reference architecture for software-defined space vehicles organized around computing-domain roles and interfaces rather than a single operating system, hypervisor or board [1]. Its proposed architecture work covers inter-domain middleware, failure and recovery, updates, lifecycle and health interfaces, and conformance. It does not specify application authorization semantics. The Foundation's architectural crosswalk examined this omission as an open scope question, not as an agreed requirement or deficiency in the RFC [2].

Application authorization is distinct from both technical capability and platform isolation. An autonomous workload may be able to navigate to a location, collect an observation or transmit data, but ability alone does not establish permission to perform that operation under current mission conditions. Recovery of a process or domain likewise need not restore its previous application authority. These distinctions motivate a bounded comparative study: which authorization and evidence semantics must be explicit to preserve consistent decisions through change, and does a spatial policy protocol add measurable value over a capability-matched alternative?

SPP 0.1 defines actor/action/space/context decisions, hierarchical space rules, conditional authorization and obligations [3]. It separates policy decision from enforcement. It does not itself define identity proofing, credential formats, policy signatures, revocation distribution or platform isolation. The experiments therefore distinguish the published core from experimental signed admission and evidence mechanisms. The contribution is a comparison of concrete mechanisms and reusable research artifacts, not a proposal that Space Grade Linux adopt SPP.

### 1.1 Relationship to established work

The underlying ideas have established precedents. NIST's attribute-based access control guidance describes authorization based on subject, object, operation and environmental attributes [13]. Contextually constrained credentials, including macaroons, provide a precedent for delegating bounded authority [14]. The IETF RATS architecture distinguishes evidence appraisal from a relying party's use of attestation results [15]. RFC 8785 addresses deterministic JSON representation for cryptographic operations [16], and selective regression testing has an extensive software-engineering literature [17]. These are contextual references, not mechanisms benchmarked in these studies. The experimental manifest is an internally developed matched comparator, not an evaluation of any of these standards or established implementations. We do not claim novelty for context-aware authorization, signed credentials, evidence appraisal or selective testing in isolation. The contribution is the bounded comparative experiment and its explicit lifecycle and execution-boundary observations.

## 2. Research questions and boundary

The research charter [4] defines a synthetic inventory mission with spatially scoped movement, sensing and reporting. The work investigates four questions: whether permission and evidence remain usable across scope, state and lifecycle changes; whether matched authorization mechanisms discriminate restricted operations; whether separate consumers interpret portable artifacts consistently; and whether unaffected evidence can be reused without changing release or execution outcomes. A simpler fixed-policy control tests whether more elaborate authorization is necessary at all in a static deployment.

The logical architecture separates a planner, an executor, and supervision/authority functions. An application decision is not an execution guarantee. For the studied model, the release path depends on current action permission, applicable admission and evidence, required obligations or restrictions, and explicit mission approval when required. The executor independently checks the supervisory veto before applying an effect. A physical scope is not a computing partition. The simulated roles do not demonstrate OS, memory, I/O or temporal isolation.

The studies use one synthetic inventory environment rather than actual vehicle software. All observations concern simulated actions and effects, not spacecraft operations, real-time bounds or certified safety behavior.

## 3. Study 1: scoped authorization and lifecycle transitions

### 3.1 Design

PA-SDV-EXP-001 compares three arms: (A) the pinned SPP evaluator with experimental admission/reliance mechanisms; (B) a static role/action allowlist with a default block; and (C) a signed capability manifest with explicit per-scope actions, conditions and restrictions [5]. The SPP and manifest arms use equivalent identity, trust, signature, time, evidence, revision, local revocation, restriction and epoch controls. All arms use the same simulator and executor/supervisor boundary. The static arm is a required comparator only in its single-scope, fixed-build connected control; its dynamic outcomes are descriptive.

The scenario has a root warehouse and three child scopes: transit, restricted and inventory. Candidate routes differ in the scopes they traverse. The mission requires an inventory count; imagery and remote reporting are optional. A child policy disallows imagery in the restricted scope, and reporting has a verified grant and a count-only obligation. The evidence-backed scenarios additionally exercise scoped admission, exact restriction acknowledgement, changes in software or material state, and bounded lifetimes.

Nine case families cover the fixed control, nominal operation, restricted routes, restart/recovery, expiration, software/state changes, communications loss, degraded operation and supervisory veto. Frozen executable inputs expanded these into 34 variants, each replayed three times in each of the three arms (306 runs). A logical clock and explicit ordering distinguish requests, decisions, hold acknowledgements, dispatch and observed effects. Required outcomes are evaluated against frozen fixture predicates. Repetition is a determinism check rather than independent sampling.

### 3.2 Original results and adversarial review

The preserved v0.2 archive [6] records agreement for all 102 SPP–manifest pairs and 1,356 required predicates satisfied per scope-aware arm. The fixed control also passed for the allowlist. In dynamic probes the allowlist produced 72 additional simulated effects over three repeats and three reports that carried a synthetic image field alongside the count. These descriptive differences arise from absent scoped rules, reporting constraints and evidence reliance; they do not distinguish SPP from the matched manifest.

SPP represented the tested fixture using four inherited root rules and one child override, compared with 16 explicitly expanded flat-manifest entries. This is a representation count, not a measured reduction in authoring effort, storage or runtime cost. Grouping or inheritance could give a manifest similar factoring.

The subsequent internal adversarial review reproduced all nine manifest-listed archive files and the checksum manifest itself, and identified two shared harness defects outside the original frozen score [7]. First, a route preview could appear eligible when both decision connectivity and trusted time were unavailable. Second, an executor could accept a local count following loss of reporting without selection of an approved reduced mission. Both scope-aware arms exhibited these behaviors. The correction was applied to the shared simulation layer, including the static control. The original archive was retained rather than overwritten.

### 3.3 Corrected results (v0.3)

The corrective specification [8] separates navigation feasibility, current application eligibility, current policy/admission evidence coverage and execution permission. A preview is not a release. An unavailable decision link or clock prevents an affirmative current eligibility determination. A reduced local count during reporting loss additionally requires a current explicitly selected approval bound to the mission, actor, scope, action, checkpoint, epoch, policy revision, context and outage generation. The executor checks expiry and revocation at use. The independent veto retains precedence. The corrected C01 oracle adds a blocking-reason assertion in each of the three repeats, increasing the original-matrix predicate count from 1,356 to 1,359 per scope-aware arm.

| Corrected result | Observation |
|:--|:--|
| Original input matrix | 306 runs; 102/102 required runs per scope-aware arm, with 1,359 required field checks per arm |
| Supplemental regression matrix | 18 variants × 3 arms × 3 repeats = 162 runs; 54/54 required runs and 537 field checks per scope-aware arm |
| SPP–manifest paired comparison | 156/156 agreement on selected outcomes and signed evidence |
| Original outcome changes | Nine expected C01 count withholdings (three arms, three repeats each); no other compared outcome differences reported |
| Reproduction and integrity | Two corrected archives byte-identical; original hashes preserved; six targeted correction tests passed |

The original and supplemental results together provide bounded evidence that the corrected model distinguishes capability, application eligibility and authority to execute [9]. No incremental authorization or lifecycle advantage was demonstrated for SPP over its matched manifest. The correction illustrates a common architectural concern rather than a weakness unique to either representation.

## 4. Study 2: portable artifacts and selective evidence reuse

### 4.1 Design and experimental contract

PA-SDV-EXP-002 compares the SPP 0.1 scoped subset with a grouped signed capability manifest. It replaces the flat representation with shared defaults and disjoint scoped overrides, giving both arms the same opportunity to factor policy and reuse per-requirement evidence. Both use three default action rules and one restricted-scope override [10, 11].

The common `sdv-int/1` contract is a bounded experimental JSON profile, not normative SPP or the Foundation's separate experimental JCS profile. It specifies Ed25519 domain-separated signatures, canonical UTF-8 JSON over a restricted integer-only value domain, explicit versions and mandatory-feature handling, and issuer roles. The contract defines subject, mission, scope, epoch, revision, challenge, lifetime and requirement bindings; evidence dependency digests; local replay and revocation inputs; and separately signed reduced-mission approvals. Unsupported mandatory semantics are rejected rather than silently downgraded [10].

Separate Python and Node producers and consumers exchange raw signed packets through a relay that records observations and requests synthetic tests but does not decide evidence validity. Producers use different fixture keys and outer encodings. Consumers separately parse bytes, verify signatures and interpret policy and evidence. Both implementations were developed internally within the same research effort using a common experimental contract and shared development process. The study therefore evaluates implementation diversity rather than independent authorship, blinded specification interpretation or interoperability between independently authored implementations.

The frozen design includes 53 cases, four producer–consumer combinations, two policy representations and two evidence modes (selective and full retest): 848 evaluations. The case groups cover wire/version behavior, authorization and recovery, selective reuse, and reduced missions with supervisor controls. A separate comparison of twelve anchor checks uses the unchanged pinned SPP evaluator for the tested core subset. Frozen expectations and signed input, trace and result archives are retained [11, 12]. The freeze is recorded in local hash manifests and provenance; it is not an independently timestamped preregistration.

### 4.2 Interoperability and version behavior

| Representation / mode | Oracle agreement | Policy artifacts accepted | Releases | Effects | Tests executed |
|:--|--:|--:|--:|--:|--:|
| SPP / selective | 212/212 | 152 | 80 | 76 | 64 |
| SPP / full | 212/212 | 152 | 80 | 76 | 276 |
| Grouped manifest / selective | 212/212 | 152 | 80 | 76 | 64 |
| Grouped manifest / full | 212/212 | 152 | 80 | 76 | 276 |

All 848 evaluations matched frozen expectations, including 424 cross-language evaluations. All 424 selective/full pairs agreed on release and effect. Twelve separate SPP anchor checks matched the pinned evaluator. All 106 corresponding policy pairs had distinct outer wire bytes and equal canonical policy bodies within their representation. Each of 2,536 verified-artifact receipts matched the corresponding issuer's canonical digests of the signed payload and body. These digest observations concern authenticated packets; they do not imply that every verified packet is authorized for use.

The known 1.0 and 1.1 encodings interoperated. Unknown versions, profiles and required features, malformed encodings, duplicate keys, prohibited numeric forms, altered bodies, wrong issuer roles and disabled issuers gave the declared outcomes. A known unsupported obligation blocked authorization even after verification. Sixteen repeat presentations of previously applied signed requests were blocked by a fixture-local spent-challenge ledger. Each row has four more releases than applied effects because the separate supervisory veto blocked those effects [11, 12].

### 4.3 Selective requalification

Evidence reuse retains the original authenticated proof and validity interval when it still satisfies the current requirement: test identity and version, subject, qualified scope, dependency digest values, sufficient observation, issuer status and lifetime. A localized software or configuration change invalidates only the records that depend on it. A shared dependency change invalidates every dependent record. A compatible policy revision, unrelated fact or relaxed threshold may retain evidence. A tightened requirement needs another measurement when existing evidence is insufficient.

Across the 18 reuse scenarios and four implementation pairs, each representation executed 60 tests in selective mode instead of 192 in full-retest mode. The observed reduction is `(192 − 60) / 192 = 68.75%`, or 132 fewer tests per arm. Across the entire matrix the corresponding counts are 64 and 276. These denominators describe different subsets and should not be conflated.

Within the frozen cases no stale, expired, revoked, tampered, misbound or wrongly scoped evidence was accepted, and no required unaffected proof was unnecessarily discarded in selective mode. A new test did not make stale or insufficient evidence acceptable. Both arms produced identical release and execution outcomes. Counts measure synthetic producer measurement lookups, not elapsed time, compute consumption, maintenance effort or aerospace qualification cost [11, 12]. Two complete runs produced byte-identical archives in the recorded environment.

### 4.4 External reproduction of the supplied implementations

On 15 December 2026 an independent external reviewer, P. Davis Jones, reported executing the archive audit and both pinned experiment packages on macOS arm64 (Darwin 25.6.0, Python 3.14.6 and Node v24.14.1), with the return record filed on 16 December [18]. The reviewer reported verifying the pinned source objects, retaining clean worktrees and making no changes to fixtures, oracles or implementation source. This differs from the original Linux x86_64 environment.

| Reproduction check | Reviewer-reported result |
|:--|:--|
| PA-SDV-001C original archive audit | Nine archive files verified; audit output byte-identical |
| EXP-001 v0.3 original and supplemental matrix | 102/102 and 54/54 required runs per scope-aware arm; 156/156 paired outcomes and signed evidence matched |
| EXP-002 v0.1 frozen oracle | 848/848 evaluations matched |
| EXP-002 pinned evaluator anchors | 12/12 matched |
| EXP-002 localized evidence reuse | 60 versus 192 synthetic tests per representation |
| Deterministic files | Reviewer reported byte-for-byte matches; differences limited to host provenance and associated checksum entries |

The reviewer classified the result as logical/semantic agreement with differing provenance, reported no blockers, and retained raw replay outputs locally. This section reports the reviewer's structured record, not a separate Foundation inspection of the raw replay archives. The reproduction strengthens evidence of repeatability across the two recorded environments; it does not establish independent implementation authorship, independent specification interpretation, correctness outside the frozen cases, production readiness, or an SPP advantage over the matched comparator.

## 5. Discussion: a mechanism-neutral interface

Taken together, the experiments do not demonstrate that SPP is superior to a capability-matched manifest. They instead provide controlled examples of application authorization and evidence contracts that can be implemented using more than one representation. The manifest comparator was deliberately constructed to match the specified controls; this is not a comparison with an independently designed authorization system. The original flat-manifest size difference does not establish a durable SPP advantage: the grouped comparator in Study 2 factors the tested policy equally well.

The results suggest five candidate architectural considerations for further study:

1. Separate domain health, navigability, policy eligibility, current evidence, release and observed execution.
2. Define when changes to actor, mission, scope, build, context, epoch and policy invalidate previous authority, rather than treating recovery as automatic authorization restoration.
3. Specify portable artifact and compatibility semantics, including explicit behavior for unsupported required semantics, independently of the choice of policy representation.
4. Express evidence dependencies and reuse conditions explicitly, preserve original proof lifetimes, and requalify affected evidence when bindings change.
5. Preserve an independent supervisory enforcement boundary and explicit reduced-mission approval where the mission contract requires it.

These are proposed application-interface questions, not normative requirements of RFC-0001. In particular, platform isolation, fault detection/recovery, real-time behavior and flight-critical safe states remain the responsibility of their respective architecture and deployment mechanisms. SPP core alone cannot reconstruct the experimental artifact contract. Trust registries, identifier namespaces, dependency identities, clock/channel facts, challenge and revocation state, obligation handlers and supervisory input were all provisioned outside the exchanged artifacts. A shared contract is essential even when the wire bytes are portable.

A useful upstream discussion would ask whether these application-level semantics belong in inter-domain interface or failure/recovery work, or should be developed through liaison with autonomy-framework communities. Adoption of SPP is not a prerequisite for addressing that question.

## 6. Threats to validity and next steps

Internal validity is bounded by shared simulators, fixture-controlled authority and clocks, and finite frozen oracles. EXP-001's original harness defects demonstrate why a passing frozen suite is not a complete assurance argument. The corrected suite covers the observed gaps, not all possible faults. The common experimental contract and shared development provenance in EXP-002 introduce correlated interpretation risks despite the distinct Python and Node implementations. External reproduction of the supplied implementations does not eliminate those risks. The stronger independently authored/blinded interoperability hypothesis and independent review of mapping effort remain untested. Repeated deterministic runs are not statistical estimates of general equivalence.

External validity is limited to synthetic inventory workloads, a bounded parser domain and the tested policy subset. Production trust distribution, persistent/distributed replay and revocation, real networks and clocks, resource and timing limits, deployment isolation, independent safety mechanisms, and actual mission software were not evaluated. No claim of real flight safety, certification, Space Grade Linux integration or institutional endorsement follows.

The next scientific step is review of the external reproduction artifacts, additional independent replays where feasible, and independently authored producer/consumer implementations using only the frozen contract and public vectors. Disagreements should be retained and classified as specification ambiguity, implementation error, or unsupported semantics. Independent comparison with other authorization designs would further test the architectural generality of the findings. In particular, the tested dependency bindings are assumed complete and trustworthy. Missing or incorrect dependency models in a deployed system could invalidate the reuse argument; the experiment does not prove their completeness. The absence of observed disagreements is not a statistical equivalence claim or an assurance case.

## 7. Conclusion

In two bounded comparative studies, SPP and matched signed capability manifests produced equivalent measured authorization, lifecycle, interoperability and selective-requalification outcomes. A fixed allowlist was adequate in its fixed-policy control, but the original dynamic cases exposed the consequences of missing scoped restrictions and evidence reliance. An experimental common artifact contract supported consistent internal cross-language interpretation and selective retesting, with the same benefit for both representations. The most defensible research contribution is therefore an explicit, mechanism-neutral application authorization boundary and a reproducible set of scenarios for challenging it. The subsequent external reproduction report supports repeatability of the supplied implementations in a second environment; independent implementation and broader validation remain the next gates.

## Research transparency

**Version history.** Version 1.1 incorporated the external reproduction report. Version 1.1.1 clarifies shared implementation provenance, the original and corrected predicate and archive counts, the scope of the shared correction, and the assumptions behind the comparator and evidence reuse. The experimental source, archived results and pinned baselines are unchanged. Earlier manuscript versions are preserved in the historical record and are no longer actively distributed.

**Potential competing interest.** The author is founder of PlaceAuth Foundation, which stewards SPP, and founder and CEO of PlaceAuth Technologies, Inc., a separate commercial company developing SPP-related products. Both study arms were developed within the Foundation research effort. The comparator was intentionally matched on the specified controls; neither experiment demonstrated an incremental SPP advantage in the measured dimensions.

**Availability.** The version-pinned source, fixtures, results, hashes and reproduction procedures are preserved in the research repository. The external reviewer reports executing the original reproduction guide; raw reproduction artifacts are retained by the reviewer and have not been inspected for this revision. This is a working paper, not peer-reviewed research or an adopted standard.

## References

1. Roche, R. (2026). [RFC-0001: Software-defined vehicle architecture for space systems](https://github.com/space-grade-linux/TSC/pull/1). Open draft; Foundation review recorded head `72a71beed7bc2cdce71785c597c97988cadf22e3`.
2. PlaceAuth Foundation (2026). [RFC-to-SPP architectural crosswalk](https://github.com/placeauth/spp-research/blob/7ff9d06f182ad1ed3fb1245e447b74e4eef98449/initiatives/PA-SDV-001A/rfc-to-spp-crosswalk.md).
3. PlaceAuth. (2026). [Spatial Policy Protocol 0.1](https://github.com/placeauth/spatial-policy-protocol/blob/b0908af62d842ae7155356553e371573c1e89197/spec/SPP-0.1.md). Working draft with normative requirements.
4. PlaceAuth Foundation. (2026). [PA-SDV-001A research charter](https://github.com/placeauth/spp-research/blob/7ff9d06f182ad1ed3fb1245e447b74e4eef98449/initiatives/PA-SDV-001A/charter.md).
5. PlaceAuth Foundation. (2026). [EXP-001 original experimental specification](https://github.com/placeauth/spp-research/blob/7ff9d06f182ad1ed3fb1245e447b74e4eef98449/initiatives/PA-SDV-001A/PA-SDV-EXP-001.md).
6. PlaceAuth Foundation. (2026). [EXP-001 v0.2 findings and limitations](https://github.com/placeauth/spp-research/blob/7ff9d06f182ad1ed3fb1245e447b74e4eef98449/initiatives/PA-SDV-001B/findings.md).
7. PlaceAuth Foundation. (2026). [EXP-001 adversarial review](https://github.com/placeauth/spp-research/blob/7ff9d06f182ad1ed3fb1245e447b74e4eef98449/initiatives/PA-SDV-001C/review.md).
8. PlaceAuth Foundation. (2026). [EXP-001 v0.3 frozen correction expectations](https://github.com/placeauth/spp-research/blob/7ff9d06f182ad1ed3fb1245e447b74e4eef98449/initiatives/PA-SDV-001D/pre-execution.md).
9. PlaceAuth Foundation. (2026). [EXP-001 v0.3 corrected findings and reproduction package](https://github.com/placeauth/spp-research/tree/7ff9d06f182ad1ed3fb1245e447b74e4eef98449/initiatives/PA-SDV-001D).
10. PlaceAuth Foundation. (2026). [EXP-002 frozen wire and scoring contract](https://github.com/placeauth/spp-research/blob/41ecbdae5b33a81799c9ea3efe1e42c64a191575/initiatives/PA-SDV-002A/contract.md).
11. PlaceAuth Foundation. (2026). [EXP-002 comparative results matrix](https://github.com/placeauth/spp-research/blob/41ecbdae5b33a81799c9ea3efe1e42c64a191575/initiatives/PA-SDV-002A/results-matrix.md).
12. PlaceAuth Foundation. (2026). [EXP-002 findings and reproduction package](https://github.com/placeauth/spp-research/tree/41ecbdae5b33a81799c9ea3efe1e42c64a191575/initiatives/PA-SDV-002A).

13. NIST (2014, updated 2019). [Guide to Attribute Based Access Control (ABAC) Definition and Considerations](https://csrc.nist.gov/pubs/sp/800/162/upd2/final). SP 800-162.
14. Birgisson, A., Politz, J. G., Erlingsson, U., Taly, A., Vrable, M., and Lentczner, M. (2014). [Macaroons: Cookies with Contextual Caveats for Decentralized Authorization in the Cloud](https://www.ndss-symposium.org/ndss2014/ndss-2014-programme/macaroons-cookies-contextual-caveats-decentralized-authorization-cloud/). NDSS.
15. IETF (2023). [Remote ATtestation procedureS (RATS) Architecture](https://www.rfc-editor.org/rfc/rfc9334.html). RFC 9334.
16. IETF (2020). [JSON Canonicalization Scheme (JCS)](https://www.rfc-editor.org/rfc/rfc8785.html). RFC 8785.
17. Rothermel, G., and Harrold, M. J. (1996). [Analyzing Regression Test Selection Techniques](https://digitalcommons.unl.edu/csearticles/13/). IEEE Transactions on Software Engineering.

18. Jones, P. Davis (2026). [PA-SDV v1.0 external reproduction: reviewer return record](https://github.com/placeauth/spp-research/issues/1). Executed 15 December; filed 16 December. Reviewer-reported results; raw outputs not inspected for this revision.

The complete baseline commits are EXP-001 `7ff9d06f182ad1ed3fb1245e447b74e4eef98449` and EXP-002 `41ecbdae5b33a81799c9ea3efe1e42c64a191575`. See the accompanying external reproduction guide for environment, verification and reporting instructions.
