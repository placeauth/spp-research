# Foundation research announcement — v1.1.1

## Investigating authorization across software-defined autonomous systems

PlaceAuth Foundation has completed two internally reproduced comparative software experiments investigating how application authorization and supporting evidence can remain meaningful as autonomous computing domains change, recover and exchange information.

The research was motivated in part by questions raised by the Space Grade Linux RFC-0001 draft on software-defined vehicle architecture. It explores an application-level boundary rather than operating-system isolation or flight-critical control. The work is an independent Foundation research initiative; no Space Grade Linux endorsement, collaboration or integration is implied.

The first experiment compared Spatial Policy Protocol (SPP) mechanisms with a static allowlist and an equivalently scoped signed capability manifest. An internal adversarial review identified two shared simulation-harness defects, which were corrected while preserving the original experimental archive. In the corrected study, SPP and the matched manifest agreed in all 156 paired replays.

The second experiment investigated portable signed artifacts and selective evidence reuse with separate Python and Node implementations developed internally within the same research effort. All 848 evaluations matched the frozen expectations. Under the supplied dependency model, in localized reuse scenarios each policy representation executed 60 rather than 192 synthetic tests, a 68.75% reduction, with identical release and execution outcomes. The completeness of the dependency model was not tested.

Neither study demonstrated an incremental advantage for SPP over the corresponding capability-matched manifest. This finding helps clarify the next research question: what common application authorization and evidence semantics are necessary for interoperability across independent systems, irrespective of policy representation?

The experiments use synthetic fixtures and an experimental artifact contract. An independent external reviewer reported reproducing the pinned implementations on macOS arm64, with deterministic outputs matching the archived results. The raw replay files have not been inspected for this revision. Independently authored implementations and production trust distribution remain untested. The reported results do not establish flight readiness, safety certification or production performance.

*Application Authorization Across Heterogeneous Computing Domains* presents the research as a working paper, not a peer-reviewed publication. The version-pinned research packages include frozen inputs, experimental implementations, machine-readable results, integrity hashes and reproduction instructions. Version 1.1.1 retains the external reproduction report and clarifies methodological assumptions and the original and corrected counts; the experimental baselines and results are unchanged. Further independent technical scrutiny and reproduction, including negative results, are encouraged.

[Corrected authorization study (EXP-001)](https://github.com/placeauth/spp-research/tree/7ff9d06f182ad1ed3fb1245e447b74e4eef98449/initiatives/PA-SDV-001D) · [Interoperability and evidence reuse study (EXP-002)](https://github.com/placeauth/spp-research/tree/41ecbdae5b33a81799c9ea3efe1e42c64a191575/initiatives/PA-SDV-002A)
