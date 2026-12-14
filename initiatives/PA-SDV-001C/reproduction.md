# EXP-001 reproduction and artifact custody

The original run used a research checkout whose `HEAD` was `84d17e81dd718c60da5b053b4bbc9c40a2e735f3`. The runner checks that exact value. Keep the archived source and results intact. To reproduce from a later checkout, copy the original EXP-001 directory into a disposable checkout of that base. The review tested this detached-base procedure and matched all ten files in the preserved archive, including its checksum manifest. [Original provenance](../PA-SDV-001B/artifacts/provenance.json) · [Original reproduction instructions](../PA-SDV-001B/README.md)

From the `spp-research` checkout root, use the existing pinned SPP and toolkit checkouts. Replace the two source paths if those clones are elsewhere.

```sh
pa_sdv_review_dir=$(mktemp -d)
git clone --quiet --shared --no-checkout . "$pa_sdv_review_dir/research"
git -C "$pa_sdv_review_dir/research" checkout --detach 84d17e81dd718c60da5b053b4bbc9c40a2e735f3
mkdir -p "$pa_sdv_review_dir/research/initiatives"
cp -R initiatives/PA-SDV-001B "$pa_sdv_review_dir/research/initiatives/"
env -u SPP_SCHEMA_DIR PYTHONDONTWRITEBYTECODE=1 python "$pa_sdv_review_dir/research/initiatives/PA-SDV-001B/run.py" \
  --spp /workspace/scratch/pa-sdv-spp-upstream \
  --toolkit /workspace/scratch/pa-sdv-toolkit-upstream \
  --out "$pa_sdv_review_dir/artifacts"
(
  for pa_sdv_file in initiatives/PA-SDV-001B/artifacts/*; do
    cmp "$pa_sdv_file" "$pa_sdv_review_dir/artifacts/${pa_sdv_file##*/}" || exit 1
  done
)
```

Check code and artifacts against [the recorded source and artifact hashes](../PA-SDV-001B/artifacts/provenance.json). On another environment, compare logical outputs and ordered traces independently of machine provenance. A provenance difference changes its hash and the manifest even when the measured data agree.

The supplemental reader uses only Python's standard library and does not import the original runner or simulators. Run `python initiatives/PA-SDV-001C/audit_archive.py` from the checkout root. It checks the local hash manifests, executed source bytes, the full case/variant/arm/repeat key set, selected paired outcomes, and the causal relationship between archived decisions, dispatches and observed effects. Compare stdout with [the archived audit](archive-audit.json).
