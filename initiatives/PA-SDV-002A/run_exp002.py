"""Relay only signed artifact bytes and fixture snapshots between EXP-002 workers."""

import argparse
from collections import Counter, defaultdict
from contextlib import ExitStack
import hashlib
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


ROOT = Path(__file__).resolve().parent
BASELINE = "7ff9d06f182ad1ed3fb1245e447b74e4eef98449"
SPP = "b0908af62d842ae7155356553e371573c1e89197"
JCS_REFERENCE = "f30c1ccc2c557705cd0f8c775db050c4a43cc814"
FROZEN = {"contract.md", "frozen-fixtures.json", "fixture-trust.json"}
ARMS = ("spp", "manifest")
MODES = ("selective", "full")
LANGUAGES = ("py", "js")


def digest(blob):
    return hashlib.sha256(blob).hexdigest()


def serialize(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, allow_nan=False, separators=(",", ":"))


def check(condition, message):
    if not condition:
        raise ValueError(message)


def preregistration():
    inputs = {}
    for row in (ROOT / "preregistered.sha256").read_text().splitlines():
        value, name = row.split()
        check(name in FROZEN and name not in inputs, ("frozen input", name))
        check(digest((ROOT / name).read_bytes()) == value, ("changed frozen input", name))
        inputs[name] = value
    check(set(inputs) == FROZEN, "incomplete preregistration")
    return inputs


class Worker:
    def __init__(self, purpose, implementation):
        if implementation == "py":
            command = [sys.executable, "-B", str(ROOT / f"{purpose}_py.py")]
        else:
            command = ["node", str(ROOT / f"{purpose}_js.mjs")]
        self.process = subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                        text=True, encoding="utf-8")

    def __enter__(self):
        return self

    def __exit__(self, _type, _exception, _traceback):
        self.process.stdin.close()
        self.process.stdout.close()
        if self.process.wait() and _exception is None:
            raise RuntimeError("worker exited unsuccessfully")

    def exchange(self, request):
        self.process.stdin.write(serialize(request) + "\n")
        self.process.stdin.flush()
        response = self.process.stdout.readline()
        if not response:
            raise RuntimeError(f"worker stopped on {request['op']}")
        return json.loads(response)


def wire_map(issued, fresh=None):
    return {
        "policy": issued["policy"]["wire"],
        "old": {name: item["wire"] for name, item in issued["old"].items()},
        "approval": issued["approval"]["wire"] if issued["approval"] else None,
        "fresh": {name: item["wire"] for name, item in (fresh or {}).items()},
    }


def archive_digests(issued, refreshed):
    """Compare signed-byte digests reported by the workers without interpreting an artifact."""
    packets = {"policy": issued["policy"]}
    if issued["approval"]:
        packets["approval"] = issued["approval"]
    packets.update({f"old:{key}": value for key, value in issued["old"].items()})
    packets.update({f"fresh:{key}": value for key, value in refreshed.items()})
    return {key: {field: value[field] for field in ("signed_sha256", "body_sha256")} for key, value in packets.items()}


def observed_effect(reply, veto):
    if reply["release"] != "granted":
        return "withheld"
    return "supervisor_veto" if veto else "applied"


def score(expected, result):
    differences = []
    for key, value in expected.items():
        if key == "checks":
            for ident, reason in value.items():
                if result["checks"].get(ident) != reason:
                    differences.append({"field": f"checks.{ident}", "expected": reason, "actual": result["checks"].get(ident)})
        elif key not in result or serialize(result[key]) != serialize(value):
            differences.append({"field": key, "expected": value, "actual": result.get(key)})
    return differences


def experiment(fixture, trust, out):
    runs, disagreements = [], []
    issues = {}
    with ExitStack() as stack:
        producers = {lang: stack.enter_context(Worker("producer", lang)) for lang in LANGUAGES}
        consumers = {lang: stack.enter_context(Worker("consumer", lang)) for lang in LANGUAGES}
        issue_log = stack.enter_context((out / "issued.jsonl").open("w", encoding="utf-8"))
        traces = stack.enter_context((out / "traces.jsonl").open("w", encoding="utf-8"))
        for group, cases in fixture["cases"].items():
            for name, case in cases.items():
                facts = case["facts"]
                base = fixture["base"]
                overrides = facts.get("context", {})
                context = {**base, **overrides, "deps": {**base["deps"], **overrides.get("deps", {})},
                           "nonce": f"exp002:{group}:{name}", "spent": []}
                observed = {}
                for arm in ARMS:
                    job = {key: fixture[key] for key in ("base", "rules", "requirements", "old_qualified_scopes")}
                    job.update(arm=arm, context=context, facts=facts)
                    for producer, issuer in producers.items():
                        issued = issuer.exchange({**job, "op": "issue"})
                        issues[group, name, arm, producer] = (issued, context)
                        issue_log.write(serialize({"group": group, "case": name, "arm": arm, "producer": producer,
                                                   "context": context, "packets": issued}) + "\n")
                        for consumer, verifier in consumers.items():
                            for mode in MODES:
                                request = {"arm": arm, "context": context, "trust": trust, "mode": mode}
                                plan = verifier.exchange({**request, "op": "plan", "packets": wire_map(issued)})
                                desired = plan["requested"]
                                refresh = issuer.exchange({**job, "op": "test", "requested": desired})
                                declared_tests = [event["id"] for event in refresh["tests"]]
                                check(declared_tests == desired and set(refresh["fresh"]) == set(desired),
                                      ("test accounting", group, name, arm, producer, consumer, mode))
                                finish = verifier.exchange({**request, "op": "finish",
                                                           "packets": wire_map(issued, refresh["fresh"])})
                                result = {**finish, "effect": observed_effect(finish, facts.get("supervisor", False))}
                                errors = score(case["expected"][mode], result)
                                agreement = archive_digests(issued, refresh["fresh"])
                                for label, receipt in finish["receipts"].items():
                                    if agreement.get(label) != receipt:
                                        errors.append({"field": "canonical_receipt", "artifact": label})
                                # The consumer's finish phase recomputes its plan from the same bytes.
                                if any(serialize(plan[key]) != serialize(finish[key]) for key in
                                       ("stage", "action", "retained", "invalidated", "requested", "checks")):
                                    errors.append({"field": "finish_plan_differs"})
                                replay = None
                                if facts.get("replay"):
                                    consumed = [context["nonce"]] if result["effect"] == "applied" else []
                                    replay = verifier.exchange({
                                        **request, "op": "finish", "context": {**context, "spent": consumed},
                                        "packets": wire_map(issued, refresh["fresh"]),
                                    })
                                    if (replay["reason"], replay["release"], replay["requested"]) != ("replay", "blocked", []):
                                        errors.append({"field": "replay_block"})
                                record = {"group": group, "case": name, "arm": arm, "producer": producer,
                                          "consumer": consumer, "mode": mode, "errors": errors,
                                          "tests_executed": len(declared_tests), "result": result,
                                          "replay": replay is not None and replay["reason"] == "replay"}
                                runs.append(record)
                                traces.write(serialize({**record, "plan": plan, "fresh": refresh, "replay_response": replay,
                                                        "supervisor_veto": facts.get("supervisor", False)}) + "\n")
                                observed[arm, producer, consumer, mode] = {
                                    key: value for key, value in result.items() if key != "receipts"
                                }
                for arm in ARMS:
                    for mode in MODES:
                        balances = {serialize(observed[arm, p, c, mode]) for p in LANGUAGES for c in LANGUAGES}
                        if len(balances) != 1:
                            disagreements.append({"group": group, "case": name, "arm": arm, "mode": mode,
                                                  "distinct_outcomes": len(balances)})
                for producer in LANGUAGES:
                    for consumer in LANGUAGES:
                        for mode in MODES:
                            if serialize(observed["spp", producer, consumer, mode]) != serialize(
                                observed["manifest", producer, consumer, mode]
                            ):
                                disagreements.append({"group": group, "case": name, "producer": producer,
                                                      "consumer": consumer, "mode": mode, "kind": "between_arms"})
    return runs, disagreements, issues


def anchor(issues, source):
    """Check a bounded decision subset against the pinned, unchanged SPP evaluator."""
    names = {
        ("wire", "nominal_v10"): "permit",
        ("authorization", "restricted_scope_override"): "deny",
        ("authorization", "default_deny"): "deny",
        ("authorization", "unknown_scope"): "rejected",
        ("authorization", "missing_grant"): "conditional",
        ("authorization", "transmit_with_grant"): "permit",
    }
    with TemporaryDirectory(prefix="pa-sdv-002-anchor-") as directory:
        root = Path(directory)
        archive = subprocess.check_output([
            "git", "-C", str(source), "archive", SPP, "schema", "reference/policy-server/src",
        ])
        with tarfile.open(fileobj=BytesIO(archive)) as tar:
            tar.extractall(root, filter="data")
        sys.path.insert(0, str(root / "reference/policy-server/src"))
        from spp.evaluator import PolicyError, evaluate, validate_policy
        output = []
        for (group, name), expected in names.items():
            for producer in LANGUAGES:
                issued, ctx = issues[group, name, "spp", producer]
                rules = json.loads(bytes.fromhex(issued["policy"]["wire"]))["body"]["rules"]
                family, action = ctx["action"].split("/")
                request = {"request_id": ctx["nonce"], "spp_version": "0.1", "space": ctx["scope"],
                           "actor": {"id": ctx["actor"], "type": "robot"},
                           "action": {"family": family, "name": action},
                           "context": {"authorizations": ctx["grants"]}}
                validate_policy(rules)
                try:
                    observed = evaluate(rules, request)["decision"]
                except PolicyError:
                    observed = "rejected"
                output.append({"group": group, "case": name, "producer": producer,
                               "observed": observed, "expected": expected})
        return output


def summarize(runs, disagreements, issues):
    metrics = {}
    policy_equal = Counter()
    evidence_equal = Counter()
    for group, name, arm, producer in issues:
        if producer != "py":
            continue
        left = issues[group, name, arm, "py"][0]
        right = issues[group, name, arm, "js"][0]
        policy_equal[arm] += left["policy"]["body_sha256"] == right["policy"]["body_sha256"]
        evidence_equal[arm] += {k: v["body_sha256"] for k, v in left["old"].items()} == {
            k: v["body_sha256"] for k, v in right["old"].items()
        }
    for arm in ARMS:
        metrics[arm] = {}
        for mode in MODES:
            rows = [row for row in runs if row["arm"] == arm and row["mode"] == mode]
            conformance = [row for row in rows if row["group"] == "reuse"]
            metrics[arm][mode] = {
                "runs": len(rows), "matched_oracle": sum(not row["errors"] for row in rows),
                "applied": sum(row["result"]["effect"] == "applied" for row in rows),
                "releases": dict(Counter(row["result"]["release"] for row in rows)),
                "artifact_accepted": sum("policy" in row["result"]["receipts"] and
                                         row["result"]["stage"] != "artifact" for row in rows),
                "stages": dict(Counter(row["result"]["stage"] for row in rows)),
                "tests_total": sum(row["tests_executed"] for row in rows),
                "tests_reuse_cases": sum(row["tests_executed"] for row in conformance),
                "retained_reuse_cases": sum(len(row["result"]["retained"]) for row in conformance),
                "invalidated_reuse_cases": sum(len(row["result"]["invalidated"]) for row in conformance),
            }
    return {"runs": len(runs), "outcome_disagreements": len(disagreements), "metrics": metrics,
            "equal_policy_bodies_across_producers": dict(policy_equal),
            "equal_cached_evidence_sets_across_producers": dict(evidence_equal),
            "replay_attempts_blocked": sum(row["replay"] for row in runs)}


def pretty(path, data):
    path.write_text(json.dumps(data, indent=2, sort_keys=True, ensure_ascii=False, allow_nan=False) + "\n", encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--spp", type=Path, required=True, help="Existing clone containing the pinned SPP reference commit")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if os.environ.get("SPP_SCHEMA_DIR"):
        raise ValueError("unset SPP_SCHEMA_DIR for the reference anchor")
    subprocess.run(["git", "-C", str(ROOT), "merge-base", "--is-ancestor", BASELINE, "HEAD"], check=True)
    seal = preregistration()
    fixture = json.loads((ROOT / "frozen-fixtures.json").read_text())
    trust = json.loads((ROOT / "fixture-trust.json").read_text())
    out = args.out.resolve()
    check(not out.exists() or not any(out.iterdir()), "use a fresh output directory")
    check(not any(out.is_relative_to(ROOT.parent / phase) for phase in
                  ("PA-SDV-001A", "PA-SDV-001B", "PA-SDV-001C", "PA-SDV-001D")),
          "original research package is read-only to this runner")
    out.mkdir(parents=True, exist_ok=True)
    runs, disagreements, issues = experiment(fixture, trust, out)
    anchors = anchor(issues, args.spp)
    summary = summarize(runs, disagreements, issues)
    pretty(out / "results.json", {"schema": "pa-sdv-exp002-results/1", "runs": runs,
                                  "disagreements": disagreements, "anchors": anchors, "summary": summary})
    pretty(out / "provenance.json", {
        "baseline": BASELINE, "spp_reference": SPP, "jcs_reference_informational": JCS_REFERENCE,
        "schema": fixture["schema"], "frozen_sha256": seal, "source_sha256": {
            path.name: digest(path.read_bytes()) for path in sorted(ROOT.iterdir())
            if path.suffix in (".mjs", ".py")
        },
        "runtime": {"python": sys.version, "node": subprocess.check_output(["node", "--version"], text=True).strip(),
                    "system": platform.system(), "architecture": platform.machine(),
                    "cryptography": version("cryptography"), "jsonschema": version("jsonschema")},
    })
    (out / "SHA256SUMS").write_text(
        "".join(f"{digest(path.read_bytes())}  {path.name}\n" for path in sorted(out.iterdir()))
    )
    print(serialize(summary))


if __name__ == "__main__":
    main()
