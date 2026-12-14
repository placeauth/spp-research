# PA-SDV-001B — Multi-domain authorization experiment

**Executed** 2026-12-14 UTC · **Specification** PA-SDV-EXP-001 0.2 · **Status** Foundation owner review

SPP and the capability-matched signed manifest agreed in **102 of 102 paired replays**. The static allowlist passed its fixed control in all three repeats. The [comparative matrix](results-matrix.md) shows what each arm did in all nine cases. The [findings](findings.md) describe the measured policy-size difference and the limits of the comparison.

## Owner-review files

- [Pre-execution review](pre-execution-review.md) records the corrections to PA-SDV-001A. [Frozen inputs](fixtures.v0.2.json), [expected outcomes](expected.v0.2.json) and [local preregistration hashes](artifacts/preregistered.sha256) preserve the executable protocol.
- [Authorization mechanisms](authorization.py), [role and channel simulation](simulation.py) and [runner](run.py) implement the experiment. [Automated tests](test_validation.py) check the fixture contract, scoring, observer, veto, resume and restriction behavior.
- [Machine-readable results](artifacts/results.json) index all 306 runs. [Raw traces](artifacts/traces.jsonl) hold one JSON record per arm, case variant and repetition. [Provenance](artifacts/provenance.json) records versions, Git object pins, input and code hashes, and the ID/time conventions. [SHA-256 manifest](artifacts/SHA256SUMS) covers the archived results and pinned control outputs.

## Reproduce

Run from this directory in the existing `spp-research` checkout. Use Python 3.12 with the existing PyYAML, jsonschema and cryptography packages. The run used Python 3.12.14 and the package versions in [provenance](artifacts/provenance.json). Git is needed to read the pinned objects. The runner exports them into temporary directories and reads the Foundation checkouts without changing their branches.

The `--spp` checkout must contain the core, P0 and planner pins. `--toolkit` must contain the toolkit pin. The original run used the paths below. [Exact revision pins](artifacts/provenance.json)

```sh
sha256sum -c artifacts/preregistered.sha256
(cd artifacts && sha256sum -c SHA256SUMS)
PYTHONDONTWRITEBYTECODE=1 python -m unittest -v

pa_sdv_replay_dir=$(mktemp -d)
PYTHONDONTWRITEBYTECODE=1 python run.py \
  --spp /workspace/scratch/pa-sdv-spp-upstream \
  --toolkit /workspace/scratch/pa-sdv-toolkit-upstream \
  --out "$pa_sdv_replay_dir"
cmp artifacts/results.json "$pa_sdv_replay_dir/results.json"
cmp artifacts/traces.jsonl "$pa_sdv_replay_dir/traces.jsonl"
```

The runner checks the frozen manifest, runs the pinned P0 and planner demos, checks archived toolkit core results and admission/integrity controls, and then executes 34 variants across all three arms and repeats. A trace uses deterministic fixture IDs and timestamps. Environment metadata can vary across hosts. Predicate discrepancies remain in the results even when execution completes. The `required` flag identifies which arm/trial combinations belong to the frozen oracle.
