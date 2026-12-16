# Licensing activation candidate — REVIEW ONLY

PAF-RWG-ACT-001 | v0.1 | 2026-12-16 | HOLD

This directory contains staging material for a future activation change. It is **not** an effective licensing notice, contribution invitation, Foundation approval, or participant appointment. Neither the reference license texts nor the proposed mappings license any existing research material. The operative root CONTRIBUTING.md and PARTICIPANTS.md remain unchanged. Do not merge an activation change or solicit original contributions yet.

## Staged materials

- LICENSING.draft.md — proposed scoped licensing notice and path map.
- CONTRIBUTING.draft.md — proposed inbound procedures and acceptance checklist.
- PARTICIPANTS.draft.md — template and onboarding procedure only; no names or private consent records.
- ATTRIBUTION.draft.md — attribution and provenance template.
- RELEASE-CHECKLIST.md — activation controls and private decision record.
- reference-texts/Apache-2.0.txt and CC-BY-4.0.txt — unedited copies retrieved from SPDX license-list-data; source Git blobs identified below. Verify against official texts before final placement.
- reference-texts/DCO-1.1.txt — transcription of the published DCO 1.1; verify against official text before placement.

## Reference source record

| Text | Source | Git blob |
| --- | --- | --- |
| Apache-2.0 | https://github.com/spdx/license-list-data/blob/main/text/Apache-2.0.txt | 137069b823873b8bcf42979bcf8e9371052d26a2 |
| CC-BY-4.0 | https://github.com/spdx/license-list-data/blob/main/text/CC-BY-4.0.txt | 13ca539f377dc705af32b8d2ce89262298ea2f06 |
| DCO 1.1 | https://developercertificate.org/ | Not applicable; formatting transcription |

Canonical license references: https://www.apache.org/licenses/LICENSE-2.0.txt and https://creativecommons.org/licenses/by/4.0/legalcode. The SPDX copies retain their retrieved text; no assertion of byte-identical official-source comparison is made. DCO text must be verified verbatim. License texts are included solely as references, not as grants covering this repository.

## Activation strategy

After valid formation, rights-holder permission and conflict review, prepare a clean activation branch from the actual main head. Do not merge the entire proposal branch as an activation action. Place validated license texts in LICENSES/ and DCO in the root; publish an explicit LICENSING.md path map instead of a blanket root LICENSE. Replace root CONTRIBUTING.md and PARTICIPANTS.md with the approved versions; revise README, CHARTER and GOVERNANCE consistently with the actual decision. Review all new or altered text separately. Include no historical experimental branches or third-party reviewer outputs. Do not list any participant before effective onboarding. Record the exact activation commit, file/object rights evidence, approvals and effective date. Publish only after the authorized release action.
