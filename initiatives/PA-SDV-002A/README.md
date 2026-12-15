# PA-SDV-002A — Independent interoperability and selective evidence reuse

**Executed** 2026-12-14 UTC · **Status** Local Foundation owner review · **Profile** EXP-002 v0.1

The EXP-001 baseline was pushed and verified at `7ff9d06f182ad1ed3fb1245e447b74e4eef98449`. GitHub reported the default branch at `84d17e81dd718c60da5b053b4bbc9c40a2e735f3` after the push. EXP-002 is on the separate local branch `research/pa-sdv-002`, based on that baseline. [Published baseline branch](https://github.com/placeauth/spp-research/tree/research/pa-sdv-001)

All **848 evaluations** matched the frozen oracle, with no semantic disagreements between the two internally developed consumer implementations or between SPP and the grouped manifest. In the selective-reuse cases each arm executed **60 tests versus 192** for full retest, with the same release and execution outcomes. The two representations demonstrated the same reuse benefit within this profile. [Comparative matrix](results-matrix.md) · [Machine-readable results](artifacts/results.json)

## Owner-review package

- [Wire and scoring contract](contract.md), [frozen fixtures and expectations](frozen-fixtures.json), [fixture public keys](fixture-trust.json), and [pre-execution hashes](preregistered.sha256)
- [Python producer](producer_py.py), [Node producer](producer_js.mjs), [Python consumer](consumer_py.py), [Node consumer](consumer_js.mjs), and [byte relay and runner](run_exp002.py)
- [Signed inputs](artifacts/issued.jsonl), [observed traces and executed tests](artifacts/traces.jsonl), [provenance](artifacts/provenance.json), and [artifact hashes](artifacts/SHA256SUMS)
- [Interoperability, reuse, limitations and RFC-0001 assessment](findings.md)

## Reproduce

From this directory, use the installed Python 3.12, Node 24 and existing Python cryptography and jsonschema packages. The runner requires the EXP-001 baseline to be an ancestor, checks the preregistration and reads the unchanged pinned SPP evaluator for a separate bounded reference check. The `--spp` path must be an existing clone containing `b0908af62d842ae7155356553e371573c1e89197`. Resolved versions and source hashes are recorded in [provenance](artifacts/provenance.json).

```sh
sha256sum -c preregistered.sha256
(cd artifacts && sha256sum -c SHA256SUMS)
pa_sdv_exp002_replay=$(mktemp -d)
env -u SPP_SCHEMA_DIR PYTHONDONTWRITEBYTECODE=1 python run_exp002.py \
  --spp /workspace/scratch/pa-sdv-spp-upstream \
  --out "$pa_sdv_exp002_replay"
(
  for pa_sdv_file in artifacts/*; do
    cmp "$pa_sdv_file" "$pa_sdv_exp002_replay/${pa_sdv_file##*/}" || exit 1
  done
)
```

Two full runs in the recorded environment produced byte-identical archives. On another compatible host, compare the logical results and byte streams separately from environment provenance. The runner captures measured discrepancies in `results.json`; a completed process by itself carries no oracle verdict.
