"""Read-only, type-strict audit of the frozen EXP-001 archive."""

from collections import Counter
from hashlib import sha256
from itertools import product
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent / "PA-SDV-001B"
ARMS = ("manifest", "spp", "static")
FIELDS = (
    "decision", "gate", "block", "lifecycle", "stage", "reliance", "dispatch",
    "effect", "payload", "eligible", "pause", "ack_accepted", "checkpoint_valid",
    "issued_status",
)


def require(condition, context):
    if not condition:
        raise ValueError(context)


def strict_object(pairs):
    value = dict(pairs)
    require(len(value) == len(pairs), "duplicate JSON key")
    return value


def strict_load(text):
    def invalid_constant(token):
        raise ValueError(f"invalid JSON constant {token}")

    return json.loads(text, object_pairs_hook=strict_object, parse_constant=invalid_constant)


def canonical(value):
    # Distinguish JSON booleans and numbers in recorded predicates.
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)


def verify_manifest(manifest, directory):
    names = set()
    for line in manifest.read_text().splitlines():
        checksum, name = line.split()
        require(Path(name).name == name and name not in names, ("manifest entry", name))
        require(sha256((directory / name).read_bytes()).hexdigest() == checksum, ("digest", name))
        names.add(name)
    return names


def audit():
    artifacts = ROOT / "artifacts"
    hashed = verify_manifest(artifacts / "SHA256SUMS", artifacts)
    verify_manifest(artifacts / "preregistered.sha256", ROOT)
    fixtures = strict_load((ROOT / "fixtures.v0.2.json").read_text())
    oracle = strict_load((ROOT / "expected.v0.2.json").read_text())
    provenance = strict_load((artifacts / "provenance.json").read_text())
    for filename, checksum in provenance["implementation_sha256"].items():
        require(sha256((ROOT / filename).read_bytes()).hexdigest() == checksum, ("source digest", filename))
    index = strict_load((artifacts / "results.json").read_text())["runs"]
    pairs = {}
    predicates = Counter()
    predicates_by_kind = Counter()
    effects = Counter()
    checked_dispatch_steps = Counter()
    total_dispatch_steps = Counter()
    paired_with_same_route_details = 0
    extras = Counter()
    extra_by_case = Counter()
    report_payload_differences = 0
    trials = [(case, name) for case, cases in fixtures["cases"].items() for name in cases]
    expected_keys = {(case, name, repeat, arm) for (case, name), repeat, arm in
                     product(trials, range(1, 4), ARMS)}
    with (artifacts / "traces.jsonl").open() as traces:
        for line, summary in zip(traces, index, strict=True):
            trace = strict_load(line)
            key = tuple(trace[name] for name in ("case", "trial", "repeat", "arm"))
            require(key in expected_keys, ("duplicate or unknown run", key))
            expected_keys.remove(key)
            require(key == tuple(summary[name] for name in ("case", "trial", "repeat", "arm")),
                    ("index differs", key))
            case, name, repeat, arm = key
            events = trace["trace"]
            dispatches = {}
            decisions = {}
            rows = []
            evidence = []
            for seq, event in enumerate(events):
                require(event["sequence"] == seq and (seq == 0 or event["tick"] >= events[seq - 1]["tick"]),
                        ("trace order", key, seq))
                if event["event"] == "decision":
                    packet = event["packet"]
                    require(packet["request"] not in decisions, ("duplicate decision", key, seq))
                    decisions[packet["request"]] = packet
                elif event["event"] == "dispatch" and event["dispatch"] == "applied":
                    identity = event["request"]
                    require(event["gate"] == "allow" and identity not in dispatches and identity in decisions,
                            ("dispatch gate or correlation", key, seq))
                    dispatches[identity] = event
                elif event["event"] == "observed_effect":
                    identity = event["request"]
                    dispatch = dispatches.pop(identity, None)
                    fields = ("tick", "effect", "payload")
                    require(dispatch is not None and all(event[f] == dispatch[f] for f in fields) and
                            all(event[f] == decisions[identity][f] for f in ("scope", "action", "epoch")),
                            ("effect has no matching earlier dispatch and decision", key, seq))
                    rows.append({k: v for k, v in event.items() if k not in {"event", "sequence"}})
                elif event["event"] == "issue":
                    evidence.append([event["evidence"], event["tests"]])
            require(not dispatches and canonical(rows) == canonical(trace["observed_effects"]),
                    ("effect ledger mismatch", key))
            effects.update((arm, row["effect"]) for row in rows)
            outputs = trace["outputs"]
            required = arm in oracle["required_arms"].get(case, oracle["required_arms"]["dynamic"])
            require(required == trace["required"] == summary["required"], ("oracle scope", key))
            if required:
                expected = oracle["cases"][case][name]
                total_dispatch_steps[arm] += sum("dispatch" in data for data in outputs.values())
                for step, checks in expected.items():
                    for field, value in checks.items():
                        require(field in outputs[step] and canonical(outputs[step][field]) == canonical(value),
                                ("typed oracle mismatch", key, step, field))
                        predicates[arm] += 1
                        predicates_by_kind[arm, field] += 1
                    checked_dispatch_steps[arm] += "dispatch" in checks
            pairs[key] = outputs, canonical(evidence)
    require(not expected_keys, ("missing runs", expected_keys))
    for (case, name), repeat in product(trials, range(1, 4)):
        static, _ = pairs[case, name, repeat, "static"]
        manifest, manifest_evidence = pairs[case, name, repeat, "manifest"]
        spp, spp_evidence = pairs[case, name, repeat, "spp"]
        require(manifest_evidence == spp_evidence, ("unmatched evidence", case, name, repeat))
        require(set(manifest) == set(spp) == set(static), ("unmatched step IDs", case, name, repeat))
        for step in spp:
            m, s, b = manifest[step], spp[step], static[step]
            require(canonical({k: m[k] for k in FIELDS if k in m}) ==
                    canonical({k: s[k] for k in FIELDS if k in s}), ("paired outcomes", case, name, repeat, step))
            require(canonical(m.get("decisions")) == canonical(s.get("decisions")),
                    ("paired route details", case, name, repeat, step))
            if "decisions" in s:
                paired_with_same_route_details += 1
            if b.get("effect") and not s.get("effect"):
                extras[b["effect"]] += 1
                extra_by_case[case] += 1
            if b.get("effect") == s.get("effect") == "report" and b["payload"] != s["payload"]:
                report_payload_differences += 1
    return {
        "runs": len(pairs), "archive_files_verified": len(hashed),
        "paired_runs_with_equal_selected_outcomes_and_signed_evidence": len(pairs) // len(ARMS),
        "paired_equal_route_previews": paired_with_same_route_details,
        "required_field_equalities": dict(predicates),
        "required_field_equalities_by_kind": {f"{arm}/{field}": count
                                               for (arm, field), count in predicates_by_kind.items()},
        "required_dispatch_steps": dict(total_dispatch_steps),
        "oracle_checked_dispatch_steps": dict(checked_dispatch_steps),
        "effects_by_arm": {f"{arm}/{effect}": count for (arm, effect), count in effects.items()},
        "static_additional_effects": dict(extras), "static_additional_effects_by_case": dict(extra_by_case),
        "static_same_step_reports_with_different_payloads": report_payload_differences,
    }


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2, sort_keys=True))
