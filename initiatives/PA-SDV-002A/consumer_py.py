"""Python consumer, with its own byte parser, policy evaluator and reuse logic."""

import hashlib
import json
import re
import sys

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey


class Rejected(ValueError):
    pass


def need(condition, reason):
    if not condition:
        raise Rejected(reason)


def fields(value, required, optional=()):
    return (isinstance(value, dict) and set(required) <= value.keys()
            and value.keys() <= set(required) | set(optional))


def string_list(value):
    return isinstance(value, list) and all(isinstance(item, str) and item for item in value) and len(set(value)) == len(value)


def read_wire(wire):
    def key_pairs(pairs):
        result = {}
        for key, value in pairs:
            need(re.fullmatch(r"[A-Za-z0-9_-]+", key) and key not in result, "decode")
            result[key] = value
        return result

    def integral(token):
        result = int(token)
        need(token != "-0" and abs(result) <= 9007199254740991, "decode")
        return result

    def invalid(_):
        raise Rejected("decode")

    try:
        need(isinstance(wire, str) and re.fullmatch(r"(?:[a-f0-9]{2})+", wire), "decode")
        packet = json.loads(bytes.fromhex(wire).decode("utf-8"), object_pairs_hook=key_pairs,
                            parse_int=integral, parse_float=invalid, parse_constant=invalid)
        # Encoding the value catches unpaired surrogate escapes decoded by json.loads.
        canonical(packet)
        return packet
    except (ValueError, UnicodeError, RecursionError) as error:
        raise Rejected("decode") from error


def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


COMMON = {"v", "canon", "required"}
SHAPES = {
    "policy": {"arm", "actor", "mission", "epoch", "nonce", "rev", "iat", "exp", "rules", "requirements"},
    "evidence": {"id", "test", "ver", "actor", "scopes", "deps", "proof", "proof_id", "capture", "iat", "exp"},
    "approval": {"approval_id", "actor", "mission", "epoch", "nonce", "rev", "scope", "action", "outage", "iat", "exp"},
}


def unpack(wire, kind, context, trust, receipts, label):
    envelope = read_wire(wire)
    need(fields(envelope, {"body", "kid", "kind", "sig"}) and envelope["kind"] == kind
         and isinstance(envelope["kid"], str) and isinstance(envelope["sig"], str)
         and re.fullmatch("[0-9a-f]{128}", envelope["sig"]), "packet_shape")
    issuer = trust.get(envelope["kid"])
    need(issuer is not None, "unknown_issuer")
    need(issuer["role"] == kind, "issuer_role")
    need(kind not in context["disabled_roles"], "issuer_disabled")
    signed = canonical({key: envelope[key] for key in ("body", "kid", "kind")})
    try:
        Ed25519PublicKey.from_public_bytes(bytes.fromhex(issuer["public_hex"])).verify(
            bytes.fromhex(envelope["sig"]), b"PA-SDV-EXP-002\0" + signed,
        )
    except InvalidSignature as error:
        raise Rejected("signature") from error
    body = envelope["body"]
    receipts[label] = {"signed_sha256": hashlib.sha256(signed).hexdigest(),
                       "body_sha256": hashlib.sha256(canonical(body)).hexdigest()}
    need(fields(body, COMMON | SHAPES[kind], {"extensions"})
         and type(body["iat"]) is int and type(body["exp"]) is int, "body_shape")
    need(body["canon"] == "sdv-int/1", "unsupported_profile")
    need(body["v"] in ("1.0", "1.1"), "unsupported_version")
    need(body["required"] == [], "unsupported_feature")
    if "extensions" in body:
        need(body["v"] == "1.1" and fields(body["extensions"], {"label"})
             and isinstance(body["extensions"]["label"], str), "unsupported_extension")
    return body


def check_requirements(rows):
    need(isinstance(rows, list) and rows, "body_shape")
    found = set()
    for row in rows:
        need(fields(row, {"id", "test", "ver", "min", "deps"}) and isinstance(row["id"], str)
             and type(row["ver"]) is int and type(row["min"]) is int and string_list(row["deps"]), "body_shape")
        name = row["id"]
        need(name in {"count", "image", "report"} and row["test"] == name + "-test" and row["ver"] == 1, "unsupported_test")
        need(name not in found, "body_shape")
        found.add(name)
    return sorted(rows, key=lambda row: row["id"])


def spp_rule(rules, context, revision):
    need(fields(rules, {"spp_version", "policy_id", "policy_version", "authority", "root_space", "spaces"})
         and rules["spp_version"] == "0.1" and rules["policy_version"] == revision
         and isinstance(rules["spaces"], list), "rules_shape")
    spaces = {}
    for row in rules["spaces"]:
        need(fields(row, {"id", "parent", "rules"}) and isinstance(row["id"], str)
             and isinstance(row["rules"], list) and row["id"] not in spaces, "rules_shape")
        spaces[row["id"]] = row
    root = rules["root_space"]
    need(root in spaces and spaces[root]["parent"] is None, "rules_shape")
    for entry in spaces:
        seen = {entry}
        cursor = entry
        while cursor != root:
            cursor = spaces[cursor]["parent"]
            need(isinstance(cursor, str) and cursor in spaces and cursor not in seen, "rules_shape")
            seen.add(cursor)
        for row in spaces[entry]["rules"]:
            need(fields(row, {"action", "decision", "actor"}, {"requires", "obligations"})
                 and fields(row["action"], {"family", "name"})
                 and all(isinstance(v, str) for v in row["action"].values())
                 and fields(row["actor"], {"ids"}) and string_list(row["actor"]["ids"])
                 and row["decision"] in ("permit", "deny", "conditional")
                 and string_list(row.get("requires", []))
                 and isinstance(row.get("obligations", []), list)
                 and all(fields(item, {"type"}) and isinstance(item["type"], str)
                         for item in row.get("obligations", []))
                 and (row["decision"] != "conditional" or row.get("requires")), "rules_shape")
    cursor = context["scope"]
    need(cursor in spaces, "unknown_scope")
    while cursor is not None:
        for row in spaces[cursor]["rules"]:
            if (context["action"] == "/".join((row["action"]["family"], row["action"]["name"]))
                    and context["actor"] in row["actor"]["ids"]):
                return (row["decision"], row.get("requires", []), [x["type"] for x in row.get("obligations", [])])
        cursor = spaces[cursor]["parent"]
    return "deny", [], []


def manifest_rule(rules, context):
    need(fields(rules, {"scopes", "defaults", "groups"}) and string_list(rules["scopes"])
         and isinstance(rules["defaults"], list) and isinstance(rules["groups"], list), "rules_shape")

    def index(rows):
        result = {}
        for row in rows:
            need(fields(row, {"action", "effect"}, {"grant", "obligation"}) and isinstance(row["action"], str)
                 and row["effect"] in ("permit", "deny", "conditional") and row["action"] not in result
                 and (row["effect"] != "conditional" or isinstance(row.get("grant"), str))
                 and ("obligation" not in row or isinstance(row["obligation"], str)), "rules_shape")
            result[row["action"]] = row
        return result

    defaults = index(rules["defaults"])
    overrides = {}
    for group in rules["groups"]:
        need(fields(group, {"scopes", "overrides"}) and string_list(group["scopes"])
             and isinstance(group["overrides"], list), "rules_shape")
        group_rules = index(group["overrides"])
        for name in group["scopes"]:
            need(name in rules["scopes"] and name not in overrides, "rules_shape")
            overrides[name] = group_rules
    need(context["scope"] in rules["scopes"], "unknown_scope")
    action = context["action"]
    row = overrides.get(context["scope"], {}).get(action, defaults.get(action))
    if row is None:
        return "deny", [], []
    return row["effect"], [row["grant"]] if "grant" in row else [], [row["obligation"]] if "obligation" in row else []


def evidence(wire, requirement, job, receipts, label, *, fresh):
    if wire is None:
        return "missing"
    ctx = job["context"]
    try:
        body = unpack(wire, "evidence", ctx, job["trust"], receipts, label)
        need(body["id"] == requirement["id"] and body["test"] == requirement["test"]
             and type(body["ver"]) is int and body["ver"] == requirement["ver"], "test")
        need(body["actor"] == ctx["actor"], "subject")
        need(string_list(body["scopes"]) and ctx["scope"] in body["scopes"], "scope")
        need(isinstance(body["proof_id"], str) and body["proof_id"] not in ctx["revoked"], "revoked")
        need(body["iat"] <= ctx["now"] < body["exp"], "lifetime")
        need(isinstance(body["capture"], str) and (not fresh or body["capture"] == ctx["nonce"]), "capture")
        needed = {key: ctx["deps"][key] for key in requirement["deps"]}
        need(canonical(body["deps"]) == canonical(needed), "dependencies")
        need(type(body["proof"]) is int and body["proof"] >= requirement["min"], "threshold")
    except Rejected as error:
        return str(error)
    return "valid"


def evaluate(job):
    ctx, packets = job["context"], job["packets"]
    result = {"stage": "prerequisite", "reason": None, "action": None, "retained": [], "invalidated": [],
              "requested": [], "checks": {}, "fresh_checks": {}, "receipts": {}, "release": "blocked",
              "release_reason": None}
    try:
        need(ctx["transport"], "transport")
        need(ctx["clock"], "clock")
        result["stage"] = "artifact"
        policy = unpack(packets["policy"], "policy", ctx, job["trust"], result["receipts"], "policy")
        need(policy["arm"] == job["arm"], "wrong_arm")
        requirements = check_requirements(policy["requirements"])
        result["stage"] = "binding"
        for field, reason in (("actor", "subject"), ("mission", "mission"), ("epoch", "epoch"),
                              ("rev", "policy_revision"), ("nonce", "challenge")):
            need(canonical(policy[field]) == canonical(ctx[field]), reason)
        need(policy["iat"] <= ctx["now"] < policy["exp"], "policy_lifetime")
        need(ctx["nonce"] not in ctx["spent"], "replay")
        result["stage"] = "authorization"
        try:
            effect, grants, obligations = (spp_rule(policy["rules"], ctx, policy["rev"])
                                            if job["arm"] == "spp" else manifest_rule(policy["rules"], ctx))
        except Rejected:
            result["action"] = "rejected"
            raise
        if effect == "conditional" and all(grant in ctx["grants"] for grant in grants):
            effect = "permit"
        result["action"] = effect
        need(effect == "permit", effect)
        need(all(item == "count-only" for item in obligations), "unsupported_obligation")
        need(all(item in ctx["obligations"] for item in obligations), "obligation_ack")
        result["stage"] = "mission"
        if not ctx["report_link"]:
            need(ctx["action"] != "data/transmit", "report_link")
            need(packets["approval"] is not None, "approval_missing")
            approval = unpack(packets["approval"], "approval", ctx, job["trust"], result["receipts"], "approval")
            need(approval["approval_id"] not in ctx["revoked"], "approval_revoked")
            need(approval["iat"] <= ctx["now"] < approval["exp"], "approval_lifetime")
            need(ctx["action"] == "sensing/count" and all(
                canonical(approval[name]) == canonical(ctx[name]) for name in
                ("actor", "mission", "epoch", "nonce", "rev", "scope", "action", "outage")
            ), "approval_binding")
        result["stage"] = "evidence"
        need(all(dep in ctx["deps"] for requirement in requirements for dep in requirement["deps"]), "dependency_missing")
        for requirement in requirements:
            name = requirement["id"]
            check = evidence(packets["old"].get(name), requirement, job, result["receipts"], "old:" + name, fresh=False)
            result["checks"][name] = check
            if check != "valid":
                result["invalidated"].append(name)
            if check == "valid" and job["mode"] == "selective":
                result["retained"].append(name)
            else:
                result["requested"].append(name)
        result["stage"] = "ready"
    except Rejected as error:
        result["reason"] = result["release_reason"] = str(error)
        return result
    if job["op"] == "finish":
        if set(packets["fresh"]) - set(result["requested"]):
            result["release_reason"] = "unexpected_fresh"
            return result
        for requirement in requirements:
            name = requirement["id"]
            if name in result["requested"]:
                result["fresh_checks"][name] = evidence(
                    packets["fresh"].get(name), requirement, job, result["receipts"], "fresh:" + name, fresh=True,
                )
        for name, check in result["fresh_checks"].items():
            if check != "valid":
                result["release_reason"] = f"fresh_{name}_{check}"
                return result
        result["release"] = "granted"
    return result


if __name__ == "__main__":
    for line in sys.stdin:
        print(json.dumps(evaluate(json.loads(line)), ensure_ascii=False), flush=True)
