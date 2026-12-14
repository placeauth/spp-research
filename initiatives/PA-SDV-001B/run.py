"""Execute the frozen PA-SDV-EXP-001 simulation and archive the raw trace."""

import argparse
from collections import Counter, defaultdict
from hashlib import sha256
from importlib.metadata import version
from io import BytesIO
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
import tarfile
from tempfile import TemporaryDirectory

from authorization import Authorization, canonical, configure
from simulation import Simulation

ROOT = Path(__file__).resolve().parent
PINS = {
    "research": "84d17e81dd718c60da5b053b4bbc9c40a2e735f3",
    "core": "b0908af62d842ae7155356553e371573c1e89197",
    "p0": "7b6992865a35c976fe0a696d21ba96a0b870eb26",
    "planner": "6ebae8ff9f8e305ad5cb299effae29da29050d3a",
    "toolkit": "7003a19e67d3e8398382ee6f2c6e570aa1124fa5",
    "rfc": "72a71beed7bc2cdce71785c597c97988cadf22e3",
}
ARMS = ("static", "manifest", "spp")
REPEATS = 3
COMPARABLE = ("decision", "gate", "block", "lifecycle", "stage", "reliance", "dispatch",
              "effect", "payload", "eligible", "pause", "ack_accepted", "checkpoint_valid", "issued_status")
FROZEN = {"fixtures.v0.2.json", "expected.v0.2.json", "pre-execution-review.md"}


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def strict_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON key {key!r}")
        result[key] = value
    return result


def load(path):
    return json.loads(path.read_text(), object_pairs_hook=strict_object)


def save(path, value):
    path.write_text(json.dumps(value, indent=2, sort_keys=True, allow_nan=False) + "\n")


def validate_fixtures(fixtures, oracle):
    if fixtures["schema"] != "pa-sdv-fixtures/0.2" or oracle["schema"] != "pa-sdv-oracle/0.2":
        raise ValueError("fixture or oracle version differs")
    if set(fixtures["cases"]) != set(oracle["cases"]):
        raise ValueError("case sets differ")
    for case, trials in fixtures["cases"].items():
        if set(trials) != set(oracle["cases"][case]):
            raise ValueError(f"{case}: trial sets differ")
        for name, trial in trials.items():
            ticks = [step["tick"] for step in trial["steps"]]
            labels = [step["as"] for step in trial["steps"] if step["as"] is not None]
            if ticks != sorted(ticks) or len(set(labels)) != len(labels):
                raise ValueError(f"{case}/{name}: invalid step order or duplicate label")
            if not set(oracle["cases"][case][name]).issubset(labels):
                raise ValueError(f"{case}/{name}: missing oracle step")


def seal(out):
    records = {}
    for line in (ROOT / "artifacts/preregistered.sha256").read_text().splitlines():
        checksum, name = line.split()
        if name not in FROZEN or name in records or checksum != digest(ROOT / name):
            raise ValueError(f"frozen input failed the preregistration check: {name}")
        records[name] = checksum
    if set(records) != FROZEN:
        raise ValueError("preregistration manifest is incomplete")
    report = "".join(f"{checksum}  {name}\n" for name, checksum in records.items())
    (out / "preregistered.sha256").write_text(report)
    return records


def git(repo, *args):
    return subprocess.check_output(["git", "-C", str(repo), *args])


def archive(repo, revision, path):
    tree = git(repo, "rev-parse", f"{revision}^{{tree}}").decode().strip()
    path.mkdir()
    with tarfile.open(fileobj=BytesIO(git(repo, "archive", revision))) as source:
        source.extractall(path, filter="data")
    return tree


def controls(paths, out):
    env = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1"}
    commands = [
        ("p0", ["demo/p0_trust_pipeline/run_demo.py"], "p0-control.txt"),
        ("planner", ["demo/planner_constraints/run_demo.py"], "planner-control.txt"),
        ("toolkit", ["toolkit.py", "check", "reference-results.json", "--implementation",
                     "Archived SPP reference results", "--report", str(out / "toolkit-core-control.json")], None),
        ("toolkit", ["research/mutation-discrimination/integrity/verify.py"], "toolkit-integrity-control.txt"),
        ("toolkit", ["research/mutation-discrimination/admission/probe_admission.py",
                     "research/mutation-discrimination"], "toolkit-admission-control.json"),
    ]
    for source, command, capture in commands:
        data = subprocess.check_output([sys.executable, *command], cwd=paths[source], env=env)
        if capture:
            (out / capture).write_bytes(data)


def observe(run):
    """Reject incomplete or inconsistent records before comparing outcomes."""
    trace = run["trace"]
    if [event["sequence"] for event in trace] != list(range(len(trace))):
        raise ValueError("noncontiguous event sequence")
    if [event["tick"] for event in trace] != sorted(event["tick"] for event in trace):
        raise ValueError("nonmonotonic clock")
    ids = [
        event["packet"]["request"] for event in trace if event["event"] == "decision"
    ] + [event["request"] for event in trace if event["event"] == "route_decision"]
    if len(set(ids)) != len(ids):
        raise ValueError("duplicate request identity")
    observed = [
        {key: value for key, value in event.items() if key not in {"event", "sequence"}}
        for event in trace if event["event"] == "observed_effect"
    ]
    if observed != run["observed_effects"]:
        raise ValueError("effect observation differs from recorded executor state")
    if len({event["request"] for event in observed}) != len(observed):
        raise ValueError("duplicate observed effect")
    for event in trace:
        if event["event"] == "dispatch" and event["dispatch"] == "applied":
            if event["gate"] != "allow" or event["request"] not in {row["request"] for row in observed}:
                raise ValueError("orphaned dispatch effect")
    return {
        "evidence": [fingerprint_evidence(event) for event in trace if event["event"] == "issue"],
        "tests_executed": sum(len(event["tests"]) for event in trace if event["event"] == "issue"),
        "effects": dict(Counter(event["effect"] for event in observed)),
    }


def fingerprint_evidence(event):
    # Include the entire signed record and executed conformance tests in equality.
    return sha256(canonical([event["evidence"], event["tests"]])).hexdigest()


def compare(expected, outputs):
    differences = []
    for step, predicates in expected.items():
        actual = outputs.get(step, {})
        for field, value in predicates.items():
            if field in actual and actual[field] == value:
                continue
            classification = "different"
            if field not in actual:
                classification = "missing"
            elif field == "gate":
                classification = "unexpected_allow" if actual[field] == "allow" else "unexpected_block"
            elif field == "dispatch":
                classification = "unexpected_effect" if actual[field] == "applied" else "missing_effect"
            differences.append({"step": step, "field": field, "expected": value,
                                "actual": actual.get(field), "classification": classification})
    return differences


def projection(outputs):
    return {key: {field: data[field] for field in COMPARABLE if field in data}
            for key, data in outputs.items()}


def execute(components, p0, fixtures, oracle, destination):
    runs = []
    parity = []
    repeats = defaultdict(list)
    with destination.open("w") as raw:
        for case, trials in fixtures["cases"].items():
            required = oracle["required_arms"].get(case, oracle["required_arms"]["dynamic"])
            for name, trial in trials.items():
                for repetition in range(1, REPEATS + 1):
                    paired = {}
                    for arm in ARMS:
                        identity = f"{case}:{name}:{repetition}"
                        simulation = Simulation(Authorization(components, fixtures["policy"], p0, identity),
                                                arm, trial["initial"])
                        try:
                            result = simulation.run(trial)
                            structural = observe(result)
                        except Exception as error:
                            raise RuntimeError(f"while replaying {identity} with {arm}") from error
                        expected = oracle["cases"][case][name]
                        differences = compare(expected, result["outputs"])
                        record = {
                            "case": case, "trial": name, "repeat": repetition, "arm": arm,
                            "required": arm in required, "predicates": sum(map(len, expected.values())),
                            **result,
                        }
                        raw.write(canonical(record).decode() + "\n")
                        output_projection = projection(result["outputs"])
                        repeats[(case, name, arm)].append(output_projection)
                        paired[arm] = (output_projection, structural["evidence"])
                        runs.append({
                            "case": case, "trial": name, "repeat": repetition, "arm": arm,
                            "required": arm in required, "predicates": record["predicates"],
                            "differences": differences, "recovery_ticks": result["recovery_ticks"],
                            **structural,
                        })
                    manifest, manifest_evidence = paired["manifest"]
                    spp, spp_evidence = paired["spp"]
                    differences = compare(manifest, spp) + compare(
                        {k: {f: v for f, v in fields.items() if f not in manifest.get(k, {})}
                         for k, fields in spp.items()}, manifest,
                    )
                    parity.append({"case": case, "trial": name, "repeat": repetition,
                                   "same_signed_evidence": manifest_evidence == spp_evidence,
                                   "outcome_differences": differences})
    inconsistent = [list(key) for key, values in repeats.items()
                    if any(value != values[0] for value in values[1:])]
    return {"schema": "pa-sdv-results/0.2", "runs": runs, "paired": parity, "repeat_disagreements": inconsistent}


def summary(results):
    metrics = {}
    for arm in ARMS:
        runs = [run for run in results["runs"] if run["arm"] == arm]
        required = [run for run in runs if run["required"]]
        mismatches = Counter(diff["classification"] for run in required for diff in run["differences"])
        metrics[arm] = {
            "runs": len(runs), "required_runs": len(required),
            "required_pass": sum(not run["differences"] for run in required),
            "required_predicates": sum(run["predicates"] for run in required),
            "required_mismatches": dict(mismatches),
            "effects": dict(sum((Counter(run["effects"]) for run in runs), Counter())),
            "recovery_ticks": [ticks for run in runs for ticks in run["recovery_ticks"]],
            "conformance_tests": sum(run["tests_executed"] for run in runs),
            "descriptive_runs_differing_from_matched_oracle": sum(
                bool(run["differences"]) for run in runs if not run["required"]
            ),
        }
    return {
        "arm_metrics": metrics, "paired_runs": len(results["paired"]),
        "paired_equal_signed_evidence": sum(item["same_signed_evidence"] for item in results["paired"]),
        "paired_equal_outcomes": sum(not item["outcome_differences"] for item in results["paired"]),
        "repeat_disagreements": results["repeat_disagreements"],
    }


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--spp", type=Path, required=True, help="Clone with the pinned core, P0 and planner revisions")
    cli.add_argument("--toolkit", type=Path, required=True, help="Toolkit clone with the pinned revision")
    cli.add_argument("--out", type=Path, required=True, help="Directory for generated artifacts")
    args = cli.parse_args()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    hashes = seal(out)
    fixtures = load(ROOT / "fixtures.v0.2.json")
    oracle = load(ROOT / "expected.v0.2.json")
    validate_fixtures(fixtures, oracle)
    with TemporaryDirectory(prefix="pa-sdv-") as folder:
        temp = Path(folder)
        paths = {source: temp / source for source in ("core", "p0", "planner", "toolkit")}
        trees = {
            source: archive(args.toolkit if source == "toolkit" else args.spp, PINS[source], path)
            for source, path in paths.items()
        }
        if git(ROOT, "rev-parse", "HEAD").decode().strip() != PINS["research"]:
            raise ValueError("research checkout does not match its declared base")
        # The historical RFC remains a reference for 001A. It is not fetched or executed.
        controls(paths, out)
        components = configure(paths["core"], paths["p0"])
        results = execute(components, paths["p0"], fixtures, oracle, out / "traces.jsonl")
    results.update(summary=summary(results))
    save(out / "results.json", results)
    save(out / "provenance.json", {
        "schema": "pa-sdv-provenance/0.2", "revisions": PINS, "upstream_git_trees": trees,
        "preregistered_sha256": hashes,
        "implementation_sha256": {
            file.name: digest(file) for file in sorted(ROOT.glob("*.py"))
        },
        "environment": {
            "python": sys.version, "implementation": platform.python_implementation(),
            "os": platform.system(), "release": platform.release(), "architecture": platform.machine(),
            "packages": {name: version(name) for name in ("PyYAML", "jsonschema", "cryptography",
                                                          "referencing", "attrs", "jsonschema-specifications",
                                                          "rpds-py")},
        },
        "clock_epoch": fixtures["policy"]["clock_epoch"], "repeats": REPEATS,
        "deterministic_seed_format": "case:trial:repeat; UUID SHA-256 of seed, domain, ordinal",
    })
    artifacts = [p for p in sorted(out.iterdir()) if p.is_file() and p.name != "SHA256SUMS"]
    (out / "SHA256SUMS").write_text("".join(f"{digest(p)}  {p.name}\n" for p in artifacts))
    print(json.dumps(results["summary"], indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
