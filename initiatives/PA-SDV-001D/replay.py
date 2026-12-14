"""Reproduce the separately versioned EXP-001 v0.3 correction archive."""

import argparse
from collections import Counter, defaultdict
from copy import deepcopy
from importlib.metadata import version
import os
from pathlib import Path
import platform
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parent
BASELINE = ROOT.parent / "PA-SDV-001B"
REVIEW = ROOT.parent / "PA-SDV-001C"
sys.path[1:1] = [str(BASELINE), str(REVIEW)]

from audit_archive import canonical, require, strict_load, verify_manifest  # noqa: E402
from corrected_harness import CorrectedSimulation  # noqa: E402
import run as baseline  # noqa: E402

FIELDS = baseline.COMPARABLE + (
    "navigation_feasible", "application_eligibility", "decision_evidence", "admission_evidence",
    "execution_permission", "unavailable_prerequisite", "decisions", "approval_id", "approval_issued",
    "approval_revoked", "reduced_approval_id",
)


def load(path):
    return strict_load(path.read_text())


def projected(outputs, fields):
    return {step: {field: row[field] for field in fields if field in row} for step, row in outputs.items()}


def check_archive():
    """Verify the original archive and executed source without rewriting its records."""
    artifacts = BASELINE / "artifacts"
    verify_manifest(artifacts / "preregistered.sha256", BASELINE)
    names = verify_manifest(artifacts / "SHA256SUMS", artifacts)
    require(names == {path.name for path in artifacts.iterdir() if path.is_file()} - {"SHA256SUMS"},
            "original artifact set changed")
    for filename, checksum in load(artifacts / "provenance.json")["implementation_sha256"].items():
        require(baseline.digest(BASELINE / filename) == checksum, ("original implementation changed", filename))


def load_cases():
    freeze = ROOT / "preregistered.sha256"
    hashes = {}
    for line in freeze.read_text().splitlines():
        checksum, name = line.split()
        require(name not in hashes and baseline.digest(ROOT / name) == checksum, ("frozen input", name))
        hashes[name] = checksum
    require(set(hashes) == {
        "pre-execution.md", "regressions.v0.3.json", "../PA-SDV-001B/fixtures.v0.2.json",
        "../PA-SDV-001B/expected.v0.2.json", "../PA-SDV-001B/artifacts/SHA256SUMS", "../PA-SDV-001C/review.md",
    }, "preregistration changed")
    fixtures = load(BASELINE / "fixtures.v0.2.json")
    original = load(BASELINE / "expected.v0.2.json")
    baseline.validate_fixtures(fixtures, original)
    regression = load(ROOT / "regressions.v0.3.json")
    require(regression["schema"] == "pa-sdv-regressions/0.3", "regression version differs")
    oracle = deepcopy(original["cases"])
    for case, trials in regression["original_oracle_changes"].items():
        for name, changed in trials.items():
            require(changed.keys() <= oracle[case][name].keys(), ("unknown original step", case, name))
            oracle[case][name].update(changed)
    cases = [
        ("original", case, name, trial, oracle[case][name],
         original["required_arms"].get(case, original["required_arms"]["dynamic"]))
        for case, trials in fixtures["cases"].items() for name, trial in trials.items()
    ]
    for case, trials in regression["cases"].items():
        for name, trial in trials.items():
            labels = [step["as"] for step in trial["steps"] if step["as"] is not None]
            ticks = [step["tick"] for step in trial["steps"]]
            require(ticks == sorted(ticks) and len(set(labels)) == len(labels)
                    and trial["expected"].keys() <= set(labels), ("malformed regression", case, name))
            cases.append(("regression", case, name, trial, trial["expected"], ("spp", "manifest")))
    return hashes, fixtures, regression, cases


def mismatches(expected, outputs):
    return [
        {"step": step, "field": field, "expected": value, "actual": outputs.get(step, {}).get(field),
         "present": field in outputs.get(step, {})}
        for step, checks in expected.items() for field, value in checks.items()
        if field not in outputs.get(step, {}) or canonical(outputs[step][field]) != canonical(value)
    ]


def observe(result):
    structure = baseline.observe(result)
    decisions = {}
    pending = {}
    applied = set()
    approvals = {}
    revoked = set()
    outage = 0
    for event in result["trace"]:
        if event["event"] == "decision":
            decisions[event["packet"]["request"]] = event["packet"]
        elif event["event"] == "approve_reduced":
            approval = event["approval"]
            approvals[approval["approval_id"]] = approval
        elif event["event"] == "reporting_outage":
            outage = event["generation"]
        elif event["event"] == "revoke_reduced":
            revoked.add(event["approval_id"])
        elif event["event"] == "dispatch" and event["dispatch"] == "applied":
            require(event["request"] not in applied, ("duplicate execution", event["request"]))
            applied.add(event["request"])
            pending[event["request"]] = event
        elif event["event"] == "observed_effect":
            dispatch = pending.pop(event["request"], None)
            ticket = decisions[event["request"]]
            require(dispatch is not None and dispatch["gate"] == "allow"
                    and all(event[k] == dispatch[k] for k in ("tick", "effect", "payload"))
                    and all(event[k] == ticket[k] for k in ("scope", "action", "epoch")),
                    ("uncorrelated effect", event["request"]))
            if approval_id := event.get("reduced_approval_id"):
                approval = approvals[approval_id]
                require(dispatch.get("reduced_approval_id") == approval_id
                        and approval_id not in revoked and approval["outage"] == outage
                        and approval["issued"] <= event["tick"] < approval["expires"]
                        and all(approval[k] == event[k] for k in ("scope", "action", "epoch")),
                        ("uncorrelated reduced mission approval", event["request"]))
    require(not pending, "dispatch missing effect")
    return structure


def historical_records():
    records = {}
    with (BASELINE / "artifacts/traces.jsonl").open() as stream:
        for line in stream:
            row = strict_load(line)
            key = tuple(row[field] for field in ("case", "trial", "repeat", "arm"))
            require(key not in records, ("duplicate historical record", key))
            records[key] = row
    return records


def compare_original(old, new, structure, expected_changes):
    before = projected(old["outputs"], baseline.COMPARABLE)
    after = projected(new["outputs"], baseline.COMPARABLE)
    changes = {step: {"before": before[step], "after": after[step]}
               for step in before if canonical(before[step]) != canonical(after[step])}
    old_effects = baseline.observe(old)
    evidence_equal = old_effects["evidence"] == structure["evidence"]
    expected_count = Counter(old_effects["effects"])
    for step, expected in expected_changes.items():
        if before[step].get("effect") and expected.get("effect") is None:
            expected_count[before[step]["effect"]] -= 1
    return {
        "step_changes": changes, "expected_changed_steps": sorted(expected_changes),
        "unexpected_changed_steps": sorted(changes.keys() ^ expected_changes.keys())
        + [step for step, expected in expected_changes.items() if mismatches({step: expected}, after)],
        "same_evidence": evidence_equal,
        "same_recovery_ticks": old["recovery_ticks"] == new["recovery_ticks"],
        "effect_counts_expected": expected_count == Counter(structure["effects"]),
    }


def execute(components, p0, fixtures, regression, cases, destination):
    previous = historical_records()
    runs, pairs = [], []
    repeated = defaultdict(list)
    with destination.open("w") as raw:
        for suite, case, name, trial, expected, required_arms in cases:
            for repeat in range(1, baseline.REPEATS + 1):
                paired = {}
                for arm in baseline.ARMS:
                    key = (case, name, repeat, arm)
                    auth = baseline.Authorization(components, fixtures["policy"], p0, f"{case}:{name}:{repeat}")
                    simulation = CorrectedSimulation(auth, arm, trial["initial"], regression["navigation_edges"])
                    result = simulation.run(trial)
                    structure = observe(result)
                    checked = mismatches(expected, result["outputs"])
                    record = {"suite": suite, "case": case, "trial": name, "repeat": repeat, "arm": arm,
                              "required": arm in required_arms, **result}
                    raw.write(canonical(record) + "\n")
                    comparison = None
                    if suite == "original":
                        comparison = compare_original(
                            previous.pop(key), result, structure,
                            regression["original_oracle_changes"].get(case, {}).get(name, {}),
                        )
                    runs.append({
                        "suite": suite, "case": case, "trial": name, "repeat": repeat, "arm": arm,
                        "required": arm in required_arms, "predicates": sum(map(len, expected.values())),
                        "mismatches": checked, "original_comparison": comparison, **structure,
                    })
                    observations = canonical(projected(result["outputs"], FIELDS))
                    paired[arm] = observations, structure["evidence"]
                    repeated[suite, case, name, arm].append(observations)
                pairs.append({
                    "suite": suite, "case": case, "trial": name, "repeat": repeat,
                    "same_outcomes": paired["spp"][0] == paired["manifest"][0],
                    "same_signed_evidence": paired["spp"][1] == paired["manifest"][1],
                })
    require(not previous, "original matrix runs omitted")
    return runs, pairs, [list(key) for key, values in repeated.items() if len(set(values)) != 1]


def summarize(runs, pairs, unstable):
    matrix = {}
    for suite in ("original", "regression"):
        matrix[suite] = {}
        for arm in baseline.ARMS:
            selected = [row for row in runs if row["suite"] == suite and row["arm"] == arm]
            required = [row for row in selected if row["required"]]
            matrix[suite][arm] = {
                "runs": len(selected), "required_pass": sum(not row["mismatches"] for row in required),
                "required": len(required), "required_predicates": sum(row["predicates"] for row in required),
                "effects": dict(sum((Counter(row["effects"]) for row in selected), Counter())),
            }
    originals = [row["original_comparison"] for row in runs if row["suite"] == "original"]
    return {
        "matrix": matrix, "paired": len(pairs), "pairs_with_equal_outcomes": sum(row["same_outcomes"] for row in pairs),
        "pairs_with_equal_evidence": sum(row["same_signed_evidence"] for row in pairs),
        "original_runs_with_expected_outcome_changes": sum(bool(row["step_changes"]) for row in originals),
        "original_runs_with_unexpected_changes": sum(
            bool(row["unexpected_changed_steps"]) or not all(row[key] for key in (
                "same_evidence", "same_recovery_ticks", "effect_counts_expected",
            )) for row in originals
        ), "repeat_disagreements": unstable,
    }


def main():
    arguments = argparse.ArgumentParser(description=__doc__)
    arguments.add_argument("--spp", type=Path, required=True)
    arguments.add_argument("--toolkit", type=Path, required=True)
    arguments.add_argument("--out", type=Path, required=True)
    args = arguments.parse_args()
    if "SPP_SCHEMA_DIR" in os.environ:
        raise ValueError("unset SPP_SCHEMA_DIR to use the pinned schemas")
    out = args.out.resolve()
    require(not out.is_relative_to(BASELINE), "the original archive is read-only to this runner")
    require(not out.exists() or not any(out.iterdir()), "use a fresh corrected archive directory")
    check_archive()
    hashes, fixtures, regression, cases = load_cases()
    subprocess.run(["git", "-C", str(ROOT), "merge-base", "--is-ancestor", baseline.PINS["research"], "HEAD"],
                   check=True)
    out.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix="pa-sdv-03-") as directory:
        paths = {name: Path(directory) / name for name in ("core", "p0", "planner", "toolkit")}
        trees = {name: baseline.archive(args.toolkit if name == "toolkit" else args.spp,
                                        baseline.PINS[name], path) for name, path in paths.items()}
        baseline.controls(paths, out)
        components = baseline.configure(paths["core"], paths["p0"])
        runs, pairs, unstable = execute(components, paths["p0"], fixtures, regression, cases, out / "traces.jsonl")
    summary = summarize(runs, pairs, unstable)
    baseline.save(out / "results.json", {"schema": "pa-sdv-results/0.3", "runs": runs, "pairs": pairs,
                                         "summary": summary})
    package_names = ("PyYAML", "jsonschema", "cryptography", "referencing", "attrs",
                     "jsonschema-specifications", "rpds-py")
    baseline.save(out / "provenance.json", {
        "schema": "pa-sdv-provenance/0.3", "revisions": baseline.PINS, "upstream_git_trees": trees,
        "preregistered_sha256": hashes, "corrected_code_sha256": {
            path.name: baseline.digest(path) for path in sorted(ROOT.glob("*.py"))
        }, "historical_code_sha256": load(BASELINE / "artifacts/provenance.json")["implementation_sha256"],
        "archive_auditor_sha256": baseline.digest(REVIEW / "audit_archive.py"),
        "environment": {"python": sys.version, "os": platform.system(), "kernel": platform.release(),
                        "architecture": platform.machine(), "packages": {name: version(name) for name in package_names}},
        "clock_epoch": fixtures["policy"]["clock_epoch"], "id_seed": "case:trial:repeat",
    })
    (out / "SHA256SUMS").write_text("".join(
        f"{baseline.digest(path)}  {path.name}\n" for path in sorted(out.iterdir()) if path.is_file()
    ))
    print(canonical(summary))
    check_archive()
    require(all(not row["mismatches"] for row in runs if row["required"])
            and summary["original_runs_with_unexpected_changes"] == 0
            and summary["pairs_with_equal_outcomes"] == summary["pairs_with_equal_evidence"] == len(pairs)
            and not unstable, "one or more corrected replay checks failed; archive retained for review")


if __name__ == "__main__":
    main()
