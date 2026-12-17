# PA-SDV — External reproduction guide

PlaceAuth Foundation | v1.1.1 | Working-paper companion | 17 December 2026

## Purpose

Reproduce the frozen EXP-001 v0.3 and EXP-002 v0.1 experiments without changing their inputs, oracles or archived outputs. A successful replay is independent reproduction of the supplied implementation, not an independently authored implementation. A separately authored producer/consumer is a subsequent investigation.

This guide adapts the committed README procedures to a fresh reviewer checkout. An external reviewer reported executing the original guide on macOS arm64; see Issue #1. Access to the pinned repositories is required. Use the linked original instructions if an environment-specific issue arises; record any deviations.

## 1. Obtain the pinned source

Use a Linux x86_64 shell with Git, `sha256sum`, `cmp`, `mktemp`, Python and Node. Preserve a full clone (not a shallow clone), because the runners require older upstream Git objects and research ancestry. Choose a fresh directory. The example assumes a POSIX-compatible shell and GNU utilities.

```sh
set -eu
mkdir -p pa-sdv-reproduction
cd pa-sdv-reproduction
ROOT=$(pwd)
git clone https://github.com/placeauth/spp-research.git research
git clone https://github.com/placeauth/spatial-policy-protocol.git spp
git clone https://github.com/placeauth/spp-conformance-toolkit.git toolkit
git -C "$ROOT/research" checkout --detach 41ecbdae5b33a81799c9ea3efe1e42c64a191575
git -C "$ROOT/research" rev-parse HEAD
git -C "$ROOT/research" merge-base --is-ancestor \
  7ff9d06f182ad1ed3fb1245e447b74e4eef98449 HEAD
```

Verify the following Git objects exist. If missing, obtain the pinned objects from the respective upstream project; do not replace them with current HEAD.

| Repository | Role | Commit |
|---|---|---|
| spp-research | Original research base | `84d17e81dd718c60da5b053b4bbc9c40a2e735f3` |
| spp-research | EXP-001 corrected baseline | `7ff9d06f182ad1ed3fb1245e447b74e4eef98449` |
| spp-research | EXP-002 | `41ecbdae5b33a81799c9ea3efe1e42c64a191575` |
| spatial-policy-protocol | Core and sandbox | `b0908af62d842ae7155356553e371573c1e89197` |
| spatial-policy-protocol | P0 pipeline | `7b6992865a35c976fe0a696d21ba96a0b870eb26` |
| spatial-policy-protocol | Planner | `6ebae8ff9f8e305ad5cb299effae29da29050d3a` |
| spp-conformance-toolkit | Toolkit | `7003a19e67d3e8398382ee6f2c6e570aa1124fa5` |

Check the objects before proceeding:

```sh
for rev in 84d17e81dd718c60da5b053b4bbc9c40a2e735f3 \
  7ff9d06f182ad1ed3fb1245e447b74e4eef98449 \
  41ecbdae5b33a81799c9ea3efe1e42c64a191575; do
  git -C "$ROOT/research" cat-file -e "$rev^{commit}"
done
for rev in b0908af62d842ae7155356553e371573c1e89197 \
  7b6992865a35c976fe0a696d21ba96a0b870eb26 \
  6ebae8ff9f8e305ad5cb299effae29da29050d3a; do
  git -C "$ROOT/spp" cat-file -e "$rev^{commit}"
done
git -C "$ROOT/toolkit" cat-file -e 7003a19e67d3e8398382ee6f2c6e570aa1124fa5^{commit}
```

The runner archives the relevant objects, so it is not necessary to switch the upstream clones repeatedly. The RFC is a contextual reference, not a runtime dependency.

## 2. Record the environment

The committed provenance specifies Linux x86_64, Python 3.12.14, Node v24.22.3 (EXP-002), cryptography 50.0.0 and jsonschema 4.26.0. EXP-001 additionally records PyYAML 6.0.3, attrs 26.1.0, jsonschema-specifications 2025.9.1, referencing 0.37.0 and rpds-py 2026.6.3. Match these where available; record any differences. These are recorded versions, not independently verified package availability.

Use an isolated Python environment where possible. Install the necessary dependencies through your approved package source; consult upstream setup instructions for any additional prerequisites of the pinned control scripts. Do not modify fixture or evaluator source to accommodate a different host.

```sh
python --version
node --version
uname -smr
python -m pip freeze
```

Provenance is part of the archive. On a different machine, a changed environment record and its checksum can legitimately differ even if logical outputs and deterministic byte streams agree. Record this separately from a semantic discrepancy.

## 3. Preserve and check the original experiment

From the pinned research checkout, run the independent archive reader, which uses the standard library and does not import the original simulator:

```sh
cd "$ROOT/research"
python initiatives/PA-SDV-001C/audit_archive.py
```

Compare to `initiatives/PA-SDV-001C/archive-audit.json`. The reader checks archive custody, source bytes, case/variant/arm/repeat keys, selected paired outcomes and the causal relationship between decisions, dispatch and observed effects. For a full v0.2 replay, follow the [detached-base procedure](https://github.com/placeauth/spp-research/blob/7ff9d06f182ad1ed3fb1245e447b74e4eef98449/initiatives/PA-SDV-001C/reproduction.md); the original runner requires the exact original research HEAD. Do not overwrite v0.2 or treat its results as the corrected oracle.

## 4. Reproduce EXP-001 v0.3

```sh
cd "$ROOT/research/initiatives/PA-SDV-001D"
sha256sum -c preregistered.sha256
(cd artifacts-v0.3 && sha256sum -c SHA256SUMS)
PYTHONDONTWRITEBYTECODE=1 python -m unittest -v
OUT1=$(mktemp -d)
env -u SPP_SCHEMA_DIR PYTHONDONTWRITEBYTECODE=1 python replay.py \
  --spp "$ROOT/spp" --toolkit "$ROOT/toolkit" --out "$OUT1"
for f in artifacts-v0.3/*; do
  if cmp -s "$f" "$OUT1/${f##*/}"; then
    printf 'MATCH %s\n' "${f##*/}"
  else
    printf 'DIFF  %s\n' "${f##*/}"
  fi
done
```

Inspect all reported differences, not just the command exit status. Check `results.json` and ordered `traces.jsonl`, plus the original and corrected artifact manifests. Expect the following from the committed record:

- 306 original runs and 162 supplemental runs.
- 102/102 original and 54/54 supplemental required runs per scope-aware arm; 1,359 and 537 required field checks respectively.
- 156 paired SPP–manifest runs agreeing on selected outcomes and signed evidence.
- Nine expected original-to-corrected C01 withholdings (three arms, three repeats each); no other compared outcome changes reported.
- Six targeted correction tests passing; original archive hashes unchanged.
- Route preview does not grant execution, unavailable prerequisites withhold affected execution, and unapproved reduced missions withhold affected local counts. Valid approved controls and the independent veto behave as specified.

Original procedure: [PA-SDV-001D README](https://github.com/placeauth/spp-research/blob/7ff9d06f182ad1ed3fb1245e447b74e4eef98449/initiatives/PA-SDV-001D/README.md). For versions and exact hashes see its `artifacts-v0.3/provenance.json`.

## 5. Reproduce EXP-002 v0.1

```sh
cd "$ROOT/research/initiatives/PA-SDV-002A"
sha256sum -c preregistered.sha256
(cd artifacts && sha256sum -c SHA256SUMS)
OUT2=$(mktemp -d)
env -u SPP_SCHEMA_DIR PYTHONDONTWRITEBYTECODE=1 python run_exp002.py \
  --spp "$ROOT/spp" --out "$OUT2"
for f in artifacts/*; do
  if cmp -s "$f" "$OUT2/${f##*/}"; then
    printf 'MATCH %s\n' "${f##*/}"
  else
    printf 'DIFF  %s\n' "${f##*/}"
  fi
done
```

The runner can finish while recording measured discrepancies. Process completion alone is not a passing verdict. Examine `results.json`, `issued.jsonl`, `traces.jsonl` and provenance. Expected results:

| Metric | Expected |
|---|---:|
| Frozen-oracle evaluations | 848/848 |
| Cross-language evaluations | 424 |
| Separate pinned SPP anchors | 12/12 |
| Selective/full release and effect agreement | 424/424 pairs |
| Semantic disagreements between internal consumers or policy arms | 0 |
| Verified-artifact receipt digest matches | 2,536 |
| Localized reuse tests per arm | 60 selective / 192 full |
| Full matrix tests per arm | 64 selective / 276 full |
| Releases / effects per arm and mode | 80 / 76 |

The localized retesting reduction is 132/192 = 68.75% under the supplied dependency model; its completeness was not tested. It is not a production performance claim. Report any unexpected acceptance, blocking, retained stale evidence, unnecessary invalidation or supervisor bypass even if aggregate totals match.

Original procedure: [PA-SDV-002A README](https://github.com/placeauth/spp-research/blob/41ecbdae5b33a81799c9ea3efe1e42c64a191575/initiatives/PA-SDV-002A/README.md). The contract and fixtures in the same directory are frozen inputs.

## 6. Reviewer return record

Submit a reproducibility report, with raw outputs retained locally or attached through the Foundation's approved channel. Include:

- Reviewer name/affiliation if willing, date, source commit IDs and any relationship to the Foundation.
- OS, architecture, runtime and dependency versions; exact commands and modifications, if any.
- Checksum and frozen-input verification outcomes; list all compared files and differences.
- Required outcome counts and mismatched case IDs, stages, expected and observed values; retain counterexamples even if diagnosed as environment-related.
- Distinguish exact archival reproduction, logical/semantic agreement with differing provenance, partial reproduction, and non-reproduction.
- Report blockers and whether the original archive and source remained unchanged.

A separate independently authored implementation should consume the frozen `contract.md` and fixture vectors without importing the Foundation's producer or consumer decision logic. Record authorship, interpretation ambiguities, corrections and first-run disagreements separately. Do not treat successful re-execution as proof of independent-author interoperability or production assurance.

## Status

This is a reviewer-facing adaptation of the committed reproduction instructions, not a new experiment. The original packages remain authoritative. A missing pinned upstream object, unavailable recorded dependency, or failed checksum is a reproduction blocker, not a license to substitute inputs or declare success. An external reviewer reported logical/semantic agreement with differing provenance on 16 December 2026 (https://github.com/placeauth/spp-research/issues/1). Raw outputs have not been independently inspected for this revision. No independently authored implementation, production deployment, distributed trust, or flight qualification is claimed.
