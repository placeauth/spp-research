# PA-SDV-001D — Authorization harness correction

**Release** PA-SDV-EXP-001 v0.3 · **Executed** 2026-12-14 UTC · **Status** Foundation owner review

The v0.3 harness separates route planning eligibility from permission to execute, and requires a current, explicitly selected reduced-mission approval for local count during reporting loss. SPP and the signed capability manifest agreed on all 156 paired runs with identical signed evidence. [Revised findings](findings-draft.md) · [Corrected results](artifacts-v0.3/results.json)

## Review files

- [Frozen expectations](pre-execution.md), [regression fixtures and oracle](regressions.v0.3.json), and [pre-execution hashes](preregistered.sha256)
- [Shared harness corrections](corrected_harness.py), [replay runner](replay.py), and [targeted tests](test_corrections.py)
- [Machine-readable results](artifacts-v0.3/results.json), [raw ordered traces](artifacts-v0.3/traces.jsonl), [provenance](artifacts-v0.3/provenance.json), and [artifact hashes](artifacts-v0.3/SHA256SUMS)
- [EXP-002 implications](exp-002-implications.md) and [preserved EXP-001 v0.2 package](../PA-SDV-001B/README.md)

## Reproduce

From this directory, use the existing SPP and toolkit clones with the revisions listed in the corrected provenance. The runner archives the pinned Git objects, executes the original controls, checks the original v0.2 archive, replays its unchanged cases, and runs the supplemental v0.3 regressions. It requires the original research base to be an ancestor and writes only to a fresh output directory. The original runner retains its separate detached-base reproduction procedure. [Original reproduction](../PA-SDV-001C/reproduction.md)

```sh
sha256sum -c preregistered.sha256
(cd artifacts-v0.3 && sha256sum -c SHA256SUMS)
PYTHONDONTWRITEBYTECODE=1 python -m unittest -v
pa_sdv_v03_output=$(mktemp -d)
env -u SPP_SCHEMA_DIR PYTHONDONTWRITEBYTECODE=1 python replay.py \
  --spp /workspace/scratch/pa-sdv-spp-upstream \
  --toolkit /workspace/scratch/pa-sdv-toolkit-upstream \
  --out "$pa_sdv_v03_output"
(
  for pa_sdv_file in artifacts-v0.3/*; do
    cmp "$pa_sdv_file" "$pa_sdv_v03_output/${pa_sdv_file##*/}" || exit 1
  done
)
```

Two executions in the recorded environment produced byte-identical archives. On another compatible host, compare the logical trace and result files separately from environment provenance.
