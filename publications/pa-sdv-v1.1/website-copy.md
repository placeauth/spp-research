# Application Authorization Across Heterogeneous Computing Domains

Comparative evidence for portable semantics and selective requalification. Braden Glasgow · PlaceAuth Foundation · 17 December 2026 · Working paper v1.1.1 · Not peer reviewed.

[Read working paper (PDF)](working-paper.pdf) · [Markdown source](working-paper.md) · [Reproduction guide](external-reproduction-guide.md) · [Release checksums](SHA256SUMS)

## Abstract

Autonomous workloads may remain technically capable of performing an operation after the authorization or evidence supporting that operation has become invalid. This distinction is pertinent to software-defined systems in which mission, autonomy, execution and supervision are separated into computing domains. We report two controlled simulation studies comparing Spatial Policy Protocol (SPP) mechanisms with signed capability manifests under matched trust, lifecycle and enforcement assumptions. In corrected PA-SDV-EXP-001 v0.3, SPP and an equivalently scoped manifest agreed in all 156 paired replays, including recovery, expiry, scope restrictions and reduced-mission approval. A fixed allowlist was sufficient in its fixed-policy control but produced additional simulated effects in dynamic cases in the original experiment. In PA-SDV-EXP-002 v0.1, separate internally developed Python and Node producer and consumer implementations exchanged signed artifacts under a common experimental wire contract. All 848 evaluations matched frozen expectations; under the supplied dependency model, both representations executed 60 rather than 192 synthetic tests in the localized-reuse cases, a 68.75% reduction, with identical release and execution outcomes. The completeness of that dependency model was not tested. Neither study demonstrated an incremental advantage for SPP over its matched manifest in the measured dimensions. The findings support investigating a mechanism-neutral application authorization boundary, explicit lifecycle bindings, evidence dependency semantics and independent supervisory enforcement. An external reproduction report describes replay of the supplied implementations on macOS arm64, with deterministic outputs reportedly matching the archived results and differences confined to environment provenance and associated checksums. Independently authored implementations, production trust distribution and deployment-level assurance remain untested.

## External reproduction

P. Davis Jones reported reproducing the archive audit and both pinned experimental packages on macOS arm64 on 15 December 2026. The reviewer reported 156/156 matching paired outcomes and signed evidence, 848/848 matching frozen expectations, and 12/12 matching pinned SPP anchors. Deterministic outputs reportedly matched byte-for-byte; differences were confined to host provenance and associated checksums. The reviewer retains the raw replay artifacts, which have not been separately inspected for this revision.

- [Reviewer return record](https://github.com/placeauth/spp-research/issues/1)
- [EXP-001 v0.3: corrected authorization study](https://github.com/placeauth/spp-research/tree/7ff9d06f182ad1ed3fb1245e447b74e4eef98449/initiatives/PA-SDV-001D)
- [EXP-002 v0.1: portable artifacts and selective evidence reuse](https://github.com/placeauth/spp-research/tree/41ecbdae5b33a81799c9ea3efe1e42c64a191575/initiatives/PA-SDV-002A)

## Publication status

Version 1.1.1 supersedes version 1.1 and clarifies methodological assumptions and the original and corrected counts. Earlier manuscript versions remain preserved in the historical record, without active distribution. The experimental source, archived results and pinned baselines are unchanged. Independent reproduction of supplied implementations is distinct from independent implementation authorship. These are bounded synthetic studies, not flight qualification, safety certification, production assurance or institutional endorsement.
