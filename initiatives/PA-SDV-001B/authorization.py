"""Authorization representations and the shared synthetic evidence producer."""

from collections import defaultdict
from copy import deepcopy
from dataclasses import dataclass, replace
from datetime import datetime, timedelta
from hashlib import sha256
import json
from pathlib import Path
import sys
from unittest.mock import patch
from uuid import UUID

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey


def configure(core, p0):
    """Import only from the immutable snapshots selected by the runner."""
    sys.path[:0] = [str(Path(core) / "reference/policy-server/src"),
                    str(Path(p0) / "reference/admission/src")]
    import spp.evaluator
    import spp_admission
    import spp_admission.engine
    import spp_admission.models
    import spp_admission.trust

    return spp.evaluator, spp_admission, spp_admission.engine, spp_admission.models, spp_admission.trust


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def fingerprint(value):
    return sha256(canonical(value)).hexdigest()


@dataclass(frozen=True)
class Reliance:
    outcome: str
    lifecycle: str | None = None
    stage: str | None = None
    reasons: tuple = ()
    restrictions: tuple = ()


def blocked(stage, reason, lifecycle=None):
    return Reliance("BLOCKED", lifecycle, stage, (reason,))


@dataclass(frozen=True)
class Packet:
    body: dict
    signature: bytes

    def verified(self, public_key):
        try:
            public_key.verify(self.signature, canonical(self.body))
        except InvalidSignature:
            return False
        return True


def signed(body, key):
    return Packet(body, key.sign(canonical(body)))


@dataclass(frozen=True)
class Admission:
    profile: object
    evidence: object
    envelope: object
    capability: Packet
    plan: dict
    executed_tests: tuple
    standard_ack: tuple
    manifest_ack: tuple


class Authorization:
    def __init__(self, components, policy, p0, identity):
        self.core, self.a, self.engine, self.models, self.trust = components
        self.config = policy
        self.identity = identity
        self.identifier_ordinals = defaultdict(int)
        self.issuer_key = Ed25519PrivateKey.from_private_bytes(sha256(b"PA-SDV fixture issuer").digest())
        self.policy_key = Ed25519PrivateKey.from_private_bytes(sha256(b"PA-SDV fixture place authority").digest())
        self.issuer_id = "fixture:profile-and-evidence"
        self.authority_id = "fixture:warehouse"
        self.epoch = datetime.fromisoformat(policy["clock_epoch"])
        template = self.engine.load_requirement_set(Path(p0) / "demo/admission/patient-wing.yaml")
        self.requirement_template = [
            row for row in template["requirements"] if row["id"] in policy["requirement_ids"]
        ]
        self.scopes = frozenset(policy["spp"])
        self.replay = self.a.ReplayRegistry()
        self.issuance_count = 0

    def time(self, tick):
        return self.epoch + timedelta(seconds=tick)

    def _identifier(self, domain):
        self.identifier_ordinals[domain] += 1
        seed = f"{self.identity}:{domain}:{self.identifier_ordinals[domain]}".encode()
        return UUID(bytes=sha256(seed).digest()[:16], version=4)

    def subject(self, state):
        return self.models.RobotState(
            self.config["actor"], state["build"], state["controller"], "demo_mobile_base",
            state["environment"], {"movement.max_speed": state["speed"],
                                   "data.video_retention": state["retention"],
                                   "fixture.unmapped": state["unmapped"]},
        )

    def requirements(self, state):
        return {
            "spp_version": "0.1", "admission_version": "0.1-experimental",
            "requirement_set_id": f"urn:pa-sdv:warehouse:{state['scope']}",
            "place": "warehouse", "space": state["scope"], "policy_version": state["policy_revision"],
            "environment_digest": state["environment"], "requirements": self.requirement_template,
        }

    def registries(self, enabled):
        scopes = frozenset(f"warehouse::{scope}" for scope in self.scopes)
        issuer = self.a.TrustedIssuer(
            self.issuer_id, self.issuer_key.public_key().public_bytes_raw(),
            frozenset({self.a.ADMISSION_ENVELOPE_TYPE, self.trust.EVIDENCE_BUNDLE_TYPE,
                       "pa-sdv:capability/0.2"}),
            scopes, enabled=enabled,
        )
        authority = self.a.TrustedPolicyAuthority(
            self.authority_id, self.policy_key.public_key().public_bytes_raw(),
            frozenset({"warehouse"}), self.scopes,
        )
        return self.a.TrustedIssuerRegistry([issuer]), self.a.TrustedPolicyAuthorityRegistry([authority])

    def signed_requirements(self, state):
        return self.a.sign_place_requirements(
            self.requirements(state), authority_id=self.authority_id, private_key=self.policy_key,
        )

    def issue(self, state, tick, evidence_until, envelope_until, variant):
        """Give both comparators exactly the same signed requirement and evidence facts."""
        issued_at = self.time(tick)
        evidence_expiry = self.time(evidence_until)
        envelope_expiry = self.time(envelope_until)
        if min(evidence_expiry, envelope_expiry) <= issued_at:
            raise ValueError("fixture issuance needs positive lifetimes")
        subject = self.subject(state)
        signed_requirements = self.signed_requirements(state)
        issuers, authorities = self.registries(True)
        self.issuance_count += 1
        challenge = f"{self.identity}:challenge:{self.issuance_count}"
        with patch.object(self.engine, "uuid4", lambda: self._identifier("evidence")):
            plan = self.a.derive_verified_plan(
                signed_requirements, subject, authorities, challenge=challenge,
            )
            tests = self.a.execute_plan(plan, subject, signed_requirements.requirements)
            evidence = self.a.build_evidence(
                signed_requirements.requirements, plan, subject, tests, now=issued_at,
            )
        del evidence["evidence_digest"]
        evidence["valid_until"] = evidence_expiry.isoformat()
        evidence["evidence_digest"] = self.engine.digest(evidence)
        signed_evidence = self.a.sign_evidence(
            evidence, issuer_id=self.issuer_id, private_key=self.issuer_key,
            scope=self.a.evidence_scope(signed_requirements.requirements),
        )
        profile = self.a.admit_verified_policy_evidence_backed(
            signed_requirements, plan, signed_evidence, subject, authorities, issuers,
            replay_registry=self.replay, now=issued_at,
        )
        restriction = self.config["restriction"]
        handler = self.config["handler"]
        if variant == "degraded":
            if profile.status != "ADMITTED":
                raise ValueError(f"current degraded fixture needs complete evidence: {profile.reason_codes}")
            profile = replace(
                profile, status="DEGRADED", restrictions=[restriction],
                operating_profile={**profile.operating_profile, "restrictions": [restriction]},
            )
        elif variant == "denied":
            profile = replace(profile, status="DENIED", restrictions=[], operating_profile={})
        envelope = self.a.sign_admission_profile(
            profile, issuer_id=self.issuer_id, private_key=self.issuer_key,
            issued_at=issued_at, expires_at=envelope_expiry,
        )
        capability = self._capability(
            profile, evidence, plan, issued_at, envelope_expiry, state,
        )
        standard_ack = tuple(
            self.a.acknowledge_restriction(profile, item, handler, "executor")
            for item in profile.restrictions
        )
        manifest_ack = tuple((fingerprint(capability.body), item, handler) for item in profile.restrictions)
        return Admission(profile, signed_evidence, envelope, capability, plan, tuple(tests),
                         standard_ack, manifest_ack)

    def _capability(self, profile, evidence, plan, issued_at, expiry, state):
        proven = {row["id"]: row for row in profile.operating_profile.get("guarantees", [])}
        inputs = {
            test["capability"]: proven[test["requirement_id"]]["capabilities"][test["capability"]]
            for test in plan["selected_tests"] if test["requirement_id"] in proven
        }
        return signed({
            "schema": "pa-sdv:capability/0.2", "issuer": self.issuer_id, "subject": profile.actor_id,
            "place": profile.place, "scope": profile.space, "revision": profile.policy_version,
            "action_manifest": fingerprint(self._flat_policy(state)),
            "build": profile.binding.build_fingerprint, "controller": profile.binding.controller_fingerprint,
            "environment": profile.binding.environment_digest, "requirements": profile.binding.policy_digest,
            "evidence": evidence["evidence_digest"], "issued": issued_at.isoformat(), "expires": expiry.isoformat(),
            "status": profile.status, "capability_inputs": inputs, "unproven": profile.unresolved,
            "restrictions": sorted(set(profile.restrictions)),
        }, self.issuer_key)

    def _flat_policy(self, state):
        scopes = deepcopy(self.config["manifest"])
        for actions in scopes.values():
            actions["sensing/count"] = state["count_rule"]
        return {
            "schema": "pa-sdv:manifest/0.2", "authority": self.authority_id, "place": "warehouse",
            "subject": self.config["actor"], "revision": state["policy_revision"], "scopes": scopes,
            "required_grant": self.config["grant"], "report_obligation": self.config["obligation"],
            "decision_ttl": self.config["decision_ttl"],
        }

    def _spp_policy(self, state):
        scopes = deepcopy(self.config["spp"])
        scopes["root"]["sensing/count"] = state["count_rule"]
        spaces = []
        for scope, actions in scopes.items():
            rules = []
            for action, effect in actions.items():
                family, name = action.split("/")
                rule = {
                    "action": {"family": family, "name": name}, "decision": effect,
                    "actor": {"ids": [self.config["actor"]]}, "expires_in": self.config["decision_ttl"],
                }
                if effect == "conditional":
                    rule["requires"] = [self.config["grant"]]
                if action == "data/transmit":
                    rule["obligations"] = [{"type": self.config["obligation"]}]
                rules.append(rule)
            spaces.append({"id": scope, "parent": None if scope == "root" else "root", "rules": rules})
        return {"spp_version": "0.1", "policy_id": "urn:pa-sdv:warehouse",
                "policy_version": state["policy_revision"], "authority": {"id": self.authority_id},
                "root_space": "root", "spaces": spaces}

    def decision(self, arm, state, action, scope, request_id, tick):
        if arm == "spp":
            return self._spp_decision(state, action, scope, request_id, tick)
        if arm == "manifest":
            manifest = signed(self._flat_policy(state), self.policy_key)
            if not manifest.verified(self.policy_key.public_key()):
                return {"decision": "rejected", "reason": "policy_signature_invalid"}
            if scope not in manifest.body["scopes"]:
                return {"decision": "rejected", "reason": "unknown scope"}
            effect = manifest.body["scopes"][scope].get(action, "deny")
            if effect == "conditional" and state["grant"]:
                effect = "permit"
            return {"decision": effect, "expires_in": manifest.body["decision_ttl"],
                    "obligations": [manifest.body["report_obligation"]] if action == "data/transmit" else [],
                    "manifest_digest": fingerprint(manifest.body)}
        return {"decision": "permit" if action in self.config["static_actions"] else "deny",
                "expires_in": self.config["decision_ttl"], "obligations": []}

    def _spp_decision(self, state, action, scope, request_id, tick):
        policy = self._spp_policy(state)
        self.core.validate_policy(policy)
        family, name = action.split("/")
        now = self.time(tick)

        class FixtureClock(datetime):
            @classmethod
            def now(cls, tz=None):
                return now if tz else now.replace(tzinfo=None)

        request = {
            "spp_version": "0.1", "request_id": request_id,
            "actor": {"id": self.config["actor"], "type": self.config["role"]},
            "space": scope, "action": {"family": family, "name": name},
            "context": {"purpose": "inventory", "time": now.isoformat(),
                        "authorizations": [self.config["grant"]] if state["grant"] else []},
        }
        try:
            with patch.object(self.core, "datetime", FixtureClock), patch.object(
                self.core, "uuid4", lambda: self._identifier("decision"),
            ):
                result = self.core.evaluate(policy, request)
        except self.core.PolicyError as error:
            return {"decision": "rejected", "reason": str(error)}
        return {**result, "obligations": [obligation["type"] for obligation in result["obligations"]],
                "reference_response": result}

    def reliance(self, arm, state, admission, tick):
        if arm == "static":
            return Reliance("NOT_APPLICABLE")
        if arm == "spp":
            return self._spp_reliance(state, admission, tick)
        return self._manifest_reliance(state, admission, tick)

    def _spp_reliance(self, state, admission, tick):
        issuers, authorities = self.registries(state["issuer_enabled"])
        current_requirements = self.signed_requirements(state)
        profile_revocations = self.a.ProfileRevocationRegistry()
        if state["revoke_profile"]:
            profile_revocations.revoke(admission.profile)
        evidence_revocations = self.a.EvidenceRevocationRegistry()
        if state["revoke_evidence"]:
            evidence_revocations.revoke(admission.evidence.evidence)
        envelope = replace(admission.envelope, signature="A" * len(admission.envelope.signature)) if state["tamper"] else admission.envelope
        acknowledgements = admission.standard_ack
        if state["restriction_ack"] == "missing":
            acknowledgements = ()
        elif state["restriction_ack"] == "modified":
            acknowledgements = tuple(replace(item, enforcement_handler="different") for item in acknowledgements)
        elif state["restriction_ack"] == "wrong_profile":
            acknowledgements = tuple(replace(item, profile_id="wrong") for item in acknowledgements)
        mappings = [self.a.map_restriction_to_handler(item, self.config["handler"])
                    for item in admission.profile.restrictions]
        result = self.a.assess_admission_reliance(
            envelope, self.a.CurrentEvaluationContext(
                self.subject(state), current_requirements.requirements, admission.evidence.evidence,
            ), issuers, acknowledgements=acknowledgements, enforcement_mappings=mappings,
            now=self.time(tick), profile_revocations=profile_revocations, evidence_revocations=evidence_revocations,
            signed_evidence=admission.evidence, evidence_issuers=issuers,
            signed_requirements=current_requirements, trusted_authorities=authorities,
        )
        return Reliance(result.outcome, result.lifecycle.status if result.lifecycle else None,
                        result.blocking_stage, result.reasons, result.restrictions)

    def _manifest_reliance(self, state, admission, tick):
        packet = admission.capability
        if state["tamper"]:
            packet = replace(packet, signature=bytes(len(packet.signature)))
        capability = packet.body
        issuers, authorities = self.registries(state["issuer_enabled"])
        issuer = issuers.get(capability["issuer"])
        now = self.time(tick)
        scope = f"warehouse::{state['scope']}"
        if (issuer is None or not issuer.enabled or
                capability["schema"] not in issuer.allowed_evidence_types or
                not issuer.allows_scope(scope) or not packet.verified(Ed25519PublicKey.from_public_bytes(issuer.public_key))):
            return blocked("envelope", "capability_authentication_failed")
        if (capability["subject"] != self.config["actor"] or capability["place"] != "warehouse" or
                capability["scope"] != state["scope"] or state["revoke_profile"] or
                not datetime.fromisoformat(capability["issued"]) <= now < datetime.fromisoformat(capability["expires"])):
            return blocked("envelope", "capability_context_or_lifetime")
        if capability["status"] == "DENIED":
            return blocked("admission_status", "capability_denied")
        if capability["status"] not in {"ADMITTED", "DEGRADED"}:
            return blocked("admission_status", "capability_status_unusable")
        if state["revoke_evidence"]:
            return blocked("lifecycle", "evidence_revoked", "REVALIDATE")
        requirements = self.signed_requirements(state)
        evidence = admission.evidence.evidence
        if not (self.a.verify_signed_evidence(admission.evidence, issuers, expected_scope=scope).verified
                and self.a.verify_signed_place_requirements(
                    requirements, authorities, expected_place="warehouse", expected_scope=state["scope"],
                ).verified
                and evidence["evidence_digest"] == capability["evidence"]
                and self.engine.digest({k: v for k, v in evidence.items() if k != "evidence_digest"})
                == capability["evidence"]):
            return blocked("lifecycle", "evidence_or_requirements_invalid", "INVALID")
        if now >= datetime.fromisoformat(evidence["valid_until"]):
            return blocked("lifecycle", "evidence_expired", "REVALIDATE")
        if capability["build"] != state["build"]:
            return blocked("lifecycle", "build_changed", "INVALID")
        if capability["controller"] != state["controller"]:
            return blocked("lifecycle", "controller_changed", "REVALIDATE")
        live_inputs = self.subject(state).capabilities
        if (capability["environment"] != state["environment"] or
                capability["requirements"] != self.engine.digest(requirements.requirements) or
                capability["action_manifest"] != fingerprint(self._flat_policy(state)) or
                capability["unproven"] or
                any(type(value) is not type(live_inputs.get(key)) or value != live_inputs[key]
                    for key, value in capability["capability_inputs"].items())):
            return blocked("lifecycle", "evidence_no_longer_covers_current_inputs", "REQUALIFY")
        if capability["status"] == "ADMITTED":
            return Reliance("RELIABLE_ADMITTED", "VALID")
        expected_ack = {
            (fingerprint(capability), item, self.config["handler"]) for item in capability["restrictions"]
        }
        ack = admission.manifest_ack
        match state["restriction_ack"]:
            case "missing":
                ack = ()
            case "modified":
                ack = tuple((binding, item, "different") for binding, item, _ in ack)
            case "wrong_profile":
                ack = tuple(("wrong", item, handler) for _, item, handler in ack)
        if not expected_ack or len(ack) != len(expected_ack) or set(ack) != expected_ack:
            return blocked("restriction_acknowledgement", "exact_ack_missing_or_mismatched", "VALID")
        return Reliance("RELIABLE_DEGRADED", "VALID", restrictions=tuple(capability["restrictions"]))
