# PA-SDV-001A — Findings

**Source review** 2026-12-14 UTC · **Status** Owner review draft

RFC-0001 invites a decision on an open, OS- and hardware-agnostic reference architecture and leaves domain roles, interfaces, recovery, update, and conformance details to the proposed working group. The available discussion leaves application authorization's place in that architecture open. The draft offers a research context for testing that boundary. Reviewed PR head `72a71beed7bc2cdce71785c597c97988cadf22e3`. [Pinned RFC][rfc] · [Discussion][pr]

## Foundation baseline reviewed

| Source area | Finding |
| --- | --- |
| Normative protocol | SPP 0.1 supplies actor/action/physical scope/context policy evaluation, conditional authorization, obligations, versioning, freshness, and an explicit decision/enforcement split. SPP 0.1 is the repository's normative baseline text. The separate 0.2 review draft is a candidate. The v0.3 experimental preview is a release of reference work with SPP 0.1 as its protocol baseline. [SPP 0.1][core] · [0.2 candidate][candidate] · [Preview][preview] |
| Signed admission and reliance | The experimental envelope binds a locally trusted issuer to a signed profile, subject, place/space and lifetime. The subject-bound assessor considers current authenticated inputs. The P0 composition allows only lifecycle-current profiles, with exact restriction acknowledgement for `DEGRADED`, and reports `RELIABLE_ADMITTED`, `RELIABLE_DEGRADED` or `BLOCKED`. Acknowledgement describes local handler configuration. Execution needs its own evidence. The experimental Python envelope and JCS work use distinct formats. Independent JavaScript and Rust checks cover bounded vectors. [Envelope][env] · [Subject][subj] · [Restrictions][degr] · [P0 pipeline][p0] · [JavaScript vectors][js] · [Rust/JCS][rust] |
| Planner-aware constraints | The spike evaluates supplied routes with different scopes for the same task and requires a restriction mapping for the reduced-behavior route. The Open-RMF runtime report covers admitted/denied delivery eligibility. Actual dispatch and degraded runtime behavior were outside that validation. [Planner spike][planner] · [Open-RMF validation][rmf] |
| Mutation discrimination | The Foundation report records 72 matching fixture evaluations across the baseline and three mutants. Six fixtures detected reversed space precedence, one detected discarded obligations and one detected default permit. Independent reproduction used the same pinned evaluator. Sensitivity is specific to those mutations and fixtures. [Mutation report][mutation] |
| Evidence admission and independent reproduction | The separate structural preflight reproduced all ten controls across two copies of the archive. Its checks cover case identity, shape and selected metadata. The custody addendum separately verifies historical and checkout byte manifests and accounts for line-ending conversion. Structural admission, integrity, authenticity, semantic agreement and independent implementation require different evidence. [Evidence admission][admission] · [Custody verification][custody] |

The strongest candidate is dynamic application authorization across mission scopes and changes in the subject, evidence or operating context. A static allowlist may suffice under fixed conditions. A capability manifest with the same scope, trust, lifecycle and execution guards may provide equivalent outcomes without SPP. PA-SDV-EXP-001 makes that comparison explicit and scores unexpected blocks as well as incorrect allowances.

The heterogeneous domains are role and fault models on one host. The specified integrated replay, comparator arms and independent consumer comparison remain unrun. The report reflects source and evidence review, including prior terrestrial work. It supports no platform-isolation, safety, aerospace certification, flight-readiness, Space Grade Linux collaboration, or integration claim.

## Owner review package

- [Research charter](charter.md)
- [RFC-to-SPP architectural crosswalk](rfc-to-spp-crosswalk.md)
- [Architecture boundary specification](architecture-boundaries.md)
- [PA-SDV-EXP-001 experimental specification](PA-SDV-EXP-001.md)

[rfc]: https://github.com/space-grade-linux/TSC/blob/72a71beed7bc2cdce71785c597c97988cadf22e3/rfcs/0001-sdv-architecture-for-space.md
[pr]: https://github.com/space-grade-linux/TSC/pull/1
[core]: https://github.com/placeauth/spatial-policy-protocol/blob/b0908af62d842ae7155356553e371573c1e89197/spec/SPP-0.1.md
[candidate]: https://github.com/placeauth/spatial-policy-protocol/blob/ac898cbbcbe02e0a84bd42207f34e307a36e3c4f/docs/proposals/SPP-0.2-normative-working-draft.md
[preview]: https://github.com/placeauth/spatial-policy-protocol/blob/b0908af62d842ae7155356553e371573c1e89197/docs/releases/SPP-0.3.0-experimental-preview.md
[env]: https://github.com/placeauth/spatial-policy-protocol/blob/2acd6cca62eaf0a610bf89f549cf499ac7b01eee/docs/admission-envelope.md
[subj]: https://github.com/placeauth/spatial-policy-protocol/blob/7c733a53659bf8386527e386abf7624cb55f792a/docs/subject-bound-revalidation.md
[degr]: https://github.com/placeauth/spatial-policy-protocol/blob/3d8555e49c834cbbfe49917563924583a041a23b/docs/degraded-restriction-acknowledgement.md
[p0]: https://github.com/placeauth/spatial-policy-protocol/blob/7b6992865a35c976fe0a696d21ba96a0b870eb26/docs/p0-trust-pipeline.md
[js]: https://github.com/placeauth/spatial-policy-protocol/blob/b1566c9ccef3031b702fa6718f97413731edc5ee/docs/admission-trust-interoperability.md
[rust]: https://github.com/placeauth/spatial-policy-protocol/blob/f30c1ccc2c557705cd0f8c775db050c4a43cc814/docs/jcs-rust-verifier-experiment.md
[planner]: https://github.com/placeauth/spatial-policy-protocol/blob/6ebae8ff9f8e305ad5cb299effae29da29050d3a/demo/planner_constraints/README.md
[rmf]: https://github.com/placeauth/spatial-policy-protocol/blob/b0908af62d842ae7155356553e371573c1e89197/docs/open-rmf.md
[mutation]: https://github.com/placeauth/spp-conformance-toolkit/blob/7003a19e67d3e8398382ee6f2c6e570aa1124fa5/research/mutation-discrimination/REPORT.md
[admission]: https://github.com/placeauth/spp-conformance-toolkit/blob/7003a19e67d3e8398382ee6f2c6e570aa1124fa5/research/mutation-discrimination/admission/README.md
[custody]: https://github.com/placeauth/spp-conformance-toolkit/blob/7003a19e67d3e8398382ee6f2c6e570aa1124fa5/research/mutation-discrimination/integrity/VERIFICATION.md
