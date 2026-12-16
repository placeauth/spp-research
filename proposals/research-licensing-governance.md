# Research IP, licensing and working group formation — proposal

Document: PAF-RWG-IP-001 | Version 0.2 | Status: DRAFT FOR FOUNDATION REVIEW

This document proposes a future policy. It does not license any existing or future material, adopt the charter, accept contributions, appoint participants, bind the Foundation, or authorize spending. Existing terms continue unchanged. Original submissions remain on hold under CONTRIBUTING.md until the activation checklist is complete.

## 1. Licensing model

| Material | Proposed outbound license |
| --- | --- |
| Source code, experimental schemas, machine-readable policy definitions, simulation adapters and executable fixtures | Apache-2.0 |
| Original research reports, narrative RFCs and documentation | CC-BY-4.0 |
| Designated synthetic datasets and non-executable evidence artifacts | CC-BY-4.0 only after rights and content review |
| Reused material, including pinned SPP code or specification excerpts | Existing applicable terms; no automatic relicensing |
| Unknown rights, confidential artifacts, unapproved patent-sensitive material or proprietary commercial work | Exclude or hold pending clearance |

Use explicit per-file SPDX identifiers or a documented sidecar/path mapping where inline notices are impractical. Mixed files require explicit classification or separation; ambiguity blocks publication. A root license, if adopted, must state its scope and must not imply coverage of uncleared historical materials. Preserve upstream license and attribution notices and applicable NOTICE obligations. License texts must be unmodified authoritative copies. CC BY does not grant patent or trademark rights; Apache-2.0 includes a patent grant limited by section 3. Both permit commercial reuse subject to their terms. Review potential patent implications before any grant or public disclosure, including rights held outside the Foundation.

Official texts: [Apache-2.0](https://www.apache.org/licenses/LICENSE-2.0), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/legalcode), [DCO 1.1](https://developercertificate.org/).

## 2. Inbound terms (proposed)

Contributors keep their existing rights; no assignment or special commercial license is required. Require inbound licensing on the same designated terms as outbound. For original code and technical artifacts, require DCO 1.1 sign-off on each contribution commit (git commit -s) and explicit confirmation of the designated license. For narrative/data contributions, record express permission to publish the identified version under CC BY 4.0 and a statement of authority; a sign-off alone is not a substitute for a clear license designation. For non-Git submissions, document equivalent affirmative consent and provenance before incorporation. No retroactive license by silence. Record reused material, owners, terms, source, version and permissions. If an employer, university, sponsor or collaborator owns rights, obtain the necessary authorization first. Hold submissions marked not for contribution or with unclear authority. No confidential or patent-sensitive disclosure in public threads.

## 3. Attribution and affiliation

Retain original copyright and required notices. Record contributors' preferred public names or handles, provenance, acknowledgments and substantive contribution to reports. Decide authorship separately based on actual contributions and agreement; no automatic authorship or funding entitlement. Do not publish affiliation or a role without explicit consent. A person's participation is not institutional endorsement. No private contact information in the public register. Keep administrative rights evidence privately, with only necessary public references.

## 4. Formation and governance (proposed amendments)

Retain the existing charter's vendor-neutral scope, SPP 0.1 boundary and no authority to bind the Foundation. Seek rough consensus with recorded alternatives, objections and resolutions; silence is not consent. Each workstream has a consenting coordinator, defined scope, interface, acceptance criteria and review checkpoint. Use independent review when interests could affect an evaluation. A research merge is not a normative protocol change. Funding, IP commitments, partnerships, spending and formation approval remain reserved to the Foundation's authorized governance process. No preferential rights for PlaceAuth Technologies; commercial software and separately held IP remain outside the research licensing scope. No compensation promise, employment relationship or university commitment arises from participation.

## 5. Participant onboarding record (template; not an appointment)

- Preferred public name/handle:
- Optional affiliation to display, or none:
- Proposed role and precise scope:
- Explicit role acceptance and date:
- Consent to display the exact public entry:
- Relevant rights/affiliation or conflict considerations (private if sensitive):
- Applicable contribution terms version acknowledged:
- Coordinator/maintainer review and date:

Only after authorization and consent, record the agreed public entry in PARTICIPANTS.md. Independent reviewer acknowledgments may remain distinct from working group appointments.

## 6. Rights inventory and activation checklist

Prepare a rights register for the exact candidate commit. Group paths only where provenance and terms are genuinely identical. For each entry record path/version, origin, rights holder or evidence of authority, current terms, proposed terms, third-party restrictions/notices, patent/disclosure review status, disposition (cleared / preserve existing / exclude / hold), reviewer and date. Include research archives, fixtures, generated outputs, copied specification text, dependencies and submodules as applicable. Do not assume public repository visibility implies permission to relicense. Do not publish sensitive rights evidence.

- [ ] Inventory existing materials and verify Foundation authority, contributor permissions and applicable upstream terms.
- [ ] Review patent-sensitive material with rights holders and qualified counsel as appropriate; exclude uncleared material.
- [ ] Resolve exact licensing classification, exceptions, notices and scope for every retained path.
- [ ] Obtain appropriate Foundation authorization for the IP policy, working group charter and governance, including conflicts and recorded approval.
- [ ] Prepare exact authoritative license texts and DCO, scoped licensing guide, attribution notices and updated contribution procedures on a separate activation change.
- [ ] Validate path mappings and license coverage; ensure no historical terms are silently replaced and no proprietary materials are included.
- [ ] Review and approve the activation commit; publish effective date and accepted contribution procedure only after all gates pass.
- [ ] Confirm participant roles and public listing consent before populating the register.

Until completed: no new license grant, no soliciting original code/schemas, no participant appointments, no merge of an activation change.

## 7. Research scoping after formation

Use the existing synthetic inventory mission as the initial common baseline. First agree a pinned baseline, event/interface contract, shared oracle, normal control and adverse transition cases; define independent implementation and review boundaries. A proposed forensic telemetry track can cover offline MCAP replay, lease epoch and receipt-chain continuity, independently anchored terminal completeness, monotonic/UTC mapping with uncertainty and restart boundaries, and evidentiary mapping. Treat these as research questions, not guarantees. Separate a proposed hospital video_capture RFC from the baseline until jointly scoped and authorized. No real patient data, hardware control or normative SPP change. All named roles remain proposed until accepted and recorded. Funding and academic collaboration are separate proposals subject to institution and Foundation approval; no grant or compensation is promised.
