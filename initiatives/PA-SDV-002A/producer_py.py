"""Python fixture issuer and synthetic conformance test worker."""

import hashlib
import json
import sys

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey


def profile():
    return {"v": "1.0", "canon": "sdv-int/1", "required": []}


def sign(kind, body, role=None, wire=None):
    kid = "py-" + (role or kind)
    key = Ed25519PrivateKey.from_private_bytes(hashlib.sha256(("EXP002 TEST ONLY " + kid).encode()).digest())
    data = {"kind": kind, "kid": kid, "body": body}
    canonical = json.dumps(data, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()
    signature = key.sign(b"PA-SDV-EXP-002\0" + canonical).hex()
    if wire == "tamper":
        signature = ("0" if signature[0] != "0" else "1") + signature[1:]
    # Deliberately use a different outer encoding than the Node producer.
    raw = json.dumps({**data, "sig": signature}, ensure_ascii=True).encode()
    prefixes = {"duplicate": b'{"kind":"policy",', "negative_zero": b'{"probe":-0,',
                "unsafe_integer": b'{"probe":9007199254740992,', "utf8": b'{"\xff":1,'}
    if wire in prefixes:
        raw = prefixes[wire] + raw[1:]
    return {"wire": raw.hex(), "signed_sha256": hashlib.sha256(canonical).hexdigest(),
            "body_sha256": hashlib.sha256(json.dumps(
                body, ensure_ascii=False, sort_keys=True, separators=(",", ":"),
            ).encode()).hexdigest()}


def rule_for_spp(rule, actor):
    family, name = rule["action"].split("/")
    output = {"action": {"family": family, "name": name}, "decision": rule["effect"], "actor": {"ids": [actor]}}
    if "grant" in rule:
        output["requires"] = [rule["grant"]]
    if "obligation" in rule:
        output["obligations"] = [{"type": rule["obligation"]}]
    return output


def make_rules(job):
    source = job["rules"]
    facts = job["facts"]
    defaults = [dict(rule) for rule in source["defaults"]]
    if "rule_obligation" in facts:
        for rule in defaults:
            if rule["action"] == "data/transmit":
                rule["obligation"] = facts["rule_obligation"]
    if job["arm"] == "manifest":
        return {"scopes": list(source["scopes"]), "defaults": defaults, "groups": source["groups"]}
    overrides = {scope: group["overrides"] for group in source["groups"] for scope in group["scopes"]}
    spaces = []
    for scope, parent in source["scopes"].items():
        rules = defaults if scope == source["root"] else overrides.get(scope, [])
        spaces.append({"id": scope, "parent": parent,
                       "rules": [rule_for_spp(rule, job["context"]["actor"]) for rule in rules]})
    return {"spp_version": "0.1", "policy_id": "warehouse", "policy_version": job["context"]["rev"],
            "authority": {"id": "warehouse"}, "root_space": source["root"], "spaces": spaces}


def requirements(job):
    edits = job["facts"].get("requirements", {})
    return [{**entry, **edits.get(entry["id"], {})} for entry in job["requirements"]]


def evidence(entry, deps, actor, scopes, proof, issued, expires, label):
    return {**profile(), "id": entry["id"], "test": entry["test"], "ver": entry["ver"], "actor": actor,
            "scopes": scopes, "deps": {key: deps[key] for key in entry["deps"]}, "proof": proof,
            "proof_id": label + ":" + entry["id"], "capture": "prior-capture", "iat": issued, "exp": expires}


def issue(job):
    ctx, facts, base = job["context"], job["facts"], job["base"]
    policy = {**profile(), "arm": job["arm"], "rules": make_rules(job), "requirements": requirements(job),
              **{field: ctx[field] for field in ("actor", "mission", "epoch", "nonce", "rev")}, "iat": 4, "exp": 30,
              **facts.get("policy", {})}
    old = {}
    for requirement in job["requirements"]:
        name = requirement["id"]
        if name in facts.get("omit", []):
            continue
        body = evidence(requirement, base["deps"], base["actor"], job["old_qualified_scopes"][name], 8, 2, 20, "old")
        body.update(facts.get("old", {}).get(name, {}))
        old[name] = sign("evidence", body, wire=facts.get("old_wire", {}).get(name))
    approval = None
    if "approval" in facts:
        approval = sign("approval", {**profile(), "approval_id": "approval:count", "iat": 4, "exp": 20,
                                     **{field: ctx[field] for field in (
                                         "actor", "mission", "epoch", "nonce", "rev", "scope", "action", "outage",
                                     )}, **facts["approval"]})
    return {"policy": sign("policy", policy, facts.get("policy_signer"), facts.get("wire")),
            "old": old, "approval": approval}


def tests(job):
    ctx, facts = job["context"], job["facts"]
    catalog = {entry["id"]: entry for entry in requirements(job)}
    packets, events = {}, []
    for name in job["requested"]:
        # This fixture observation is the entire synthetic conformance test.
        observed_value = facts.get("measurements", {}).get(name, 9)
        events.append({"id": name, "observed_value": observed_value, "tick": ctx["now"]})
        record = evidence(catalog[name], ctx["deps"], ctx["actor"], [ctx["scope"]], observed_value,
                          ctx["now"], ctx["now"] + 5, "fresh")
        record["capture"] = ctx["nonce"]
        record.update(facts.get("fresh", {}).get(name, {}))
        packets[name] = sign("evidence", record)
    return {"fresh": packets, "tests": events}


if __name__ == "__main__":
    for line in sys.stdin:
        request = json.loads(line)
        command = {"issue": issue, "test": tests}[request["op"]]
        print(json.dumps(command(request), ensure_ascii=False), flush=True)
