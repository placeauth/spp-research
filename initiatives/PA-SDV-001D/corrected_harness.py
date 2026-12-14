"""EXP-001 v0.3 shared harness corrections over the preserved v0.2 baseline."""

from dataclasses import asdict, dataclass, fields

from authorization import fingerprint
from simulation import Executor, Simulation, Ticket


@dataclass(frozen=True)
class ReducedTicket(Ticket):
    approval_id: str


@dataclass(frozen=True)
class ReducedMissionApproval:
    approval_id: str
    mission: str
    subject: str
    scope: str
    checkpoint: str
    epoch: int
    revision: int
    context: tuple
    outage: int
    action: str
    order: int
    issued: int
    expires: int


def unavailable_prerequisite(state):
    if not state["decision_link"]:
        return "decision_path_unavailable"
    if not state["clock"]:
        return "clock_unavailable"
    return None


class MissionAuthority:
    """Trusted local fixture issuer and revocation state, separate from route preview."""

    def __init__(self):
        self.approvals = {}
        self.revoked = set()

    def issue(self, approval):
        if approval.approval_id in self.approvals:
            raise ValueError("reduced mission approval identity already exists")
        self.approvals[approval.approval_id] = approval

    def revoke(self, approval_id):
        if approval_id not in self.approvals:
            raise ValueError("unknown reduced mission approval")
        self.revoked.add(approval_id)


class CorrectedExecutor(Executor):
    def __init__(self, config, authority, reporting_available):
        super().__init__(config)
        self.mission_authority = authority
        self.reporting_outage = 0 if reporting_available else 1

    def _reduced_block(self, ticket, state, tick):
        approval_id = getattr(ticket, "approval_id", None)
        if state["report_link"]:
            return "reduced_approval_inactive" if approval_id else None
        if ticket.action == "data/transmit" and not approval_id:
            # Preserve the executor's own reporting-link disposition.
            return None
        if block := unavailable_prerequisite(state):
            return block
        approval = self.mission_authority.approvals.get(approval_id)
        if approval is None:
            return "reduced_approval_required"
        if approval_id in self.mission_authority.revoked:
            return "reduced_approval_revoked"
        if not approval.issued <= tick < approval.expires:
            return "reduced_approval_expired"
        if approval.order >= ticket.order or approval.issued > ticket.issued:
            return "reduced_approval_predates_request_required"
        current_context = tuple(state[key] for key in ("build", "controller", "environment", "grant"))
        if (approval.outage != self.reporting_outage or approval.epoch != self.epoch
                or approval.action != ticket.action or approval.mission != ticket.mission
                or approval.subject != ticket.subject or approval.checkpoint != ticket.checkpoint
                or approval.scope != ticket.scope or approval.scope != state["scope"]
                or approval.epoch != ticket.epoch or approval.revision != ticket.revision
                or approval.revision != state["policy_revision"] or approval.context != ticket.context
                or approval.context != current_context):
            return "reduced_approval_binding_mismatch"
        return None

    def consume(self, ticket, *, tick, supervisor, restrictions, state, resume, pause, pause_verified):
        # The existing executor owns veto handling and may independently hold.
        if not supervisor.veto:
            block = self._reduced_block(ticket, state, tick)
            if block:
                return self._withhold(block)
        result = super().consume(
            ticket, tick=tick, supervisor=supervisor, restrictions=restrictions, state=state,
            resume=resume, pause=pause, pause_verified=pause_verified,
        )
        if result["dispatch"] == "applied" and isinstance(ticket, ReducedTicket):
            result["reduced_approval_id"] = ticket.approval_id
            self.effects[-1]["reduced_approval_id"] = ticket.approval_id
        return result


class CorrectedSimulation(Simulation):
    def __init__(self, authorization, arm, initial, navigation_edges):
        super().__init__(authorization, arm, initial)
        self.mission_authority = MissionAuthority()
        self.executor = CorrectedExecutor(self.config, self.mission_authority, self.state["report_link"])
        if self.executor.reporting_outage:
            self.emit("reporting_outage", generation=self.executor.reporting_outage)
        self.navigation_edges = {frozenset(edge) for edge in navigation_edges}
        self.navigation_scopes = {scope for edge in self.navigation_edges for scope in edge}

    def apply_state(self, op, args):
        previously_reporting = self.state["report_link"]
        result = super().apply_state(op, args)
        if previously_reporting and not self.state["report_link"]:
            self.executor.reporting_outage += 1
            self.emit("reporting_outage", generation=self.executor.reporting_outage)
        return result

    def decide(self, name, action, approval_id=None):
        ticket = super().decide(name, action)
        if approval_id is None:
            return ticket
        if not isinstance(approval_id, str) or not approval_id:
            raise ValueError("reduced mission selection requires an approval identity")
        selected = ReducedTicket(
            **{field.name: getattr(ticket, field.name) for field in fields(Ticket)},
            approval_id=approval_id,
        )
        self.tickets[name] = selected
        self.emit("select_reduced_approval", request=ticket.request, approval_id=approval_id)
        return selected

    def apply_operation(self, op, name, args):
        if op == "approve_reduced":
            return self.approve_reduced(**args)
        if op == "revoke_reduced":
            approval_id = args["approval_id"]
            self.mission_authority.revoke(approval_id)
            self.emit("revoke_reduced", approval_id=approval_id, source="mission_authority")
            return {"approval_id": approval_id, "approval_revoked": True}
        if op in {"decide", "probe"} and "approval_id" in args:
            ticket = self.decide(name, **args)
            return self.assess(ticket) if op == "decide" else self.consume(ticket)
        return super().apply_operation(op, name, args)

    def approve_reduced(self, approval_id, expires):
        block = unavailable_prerequisite(self.state)
        if block or self.state["report_link"]:
            result = {"approval_issued": False, "block": block or "report_link_available"}
            self.emit("approval_withheld", approval_id=approval_id, **result)
            return result
        if not isinstance(approval_id, str) or not approval_id or type(expires) is not int or expires <= self.tick:
            raise ValueError("reduced approval requires an identity and a future expiration tick")
        if self.state["scope"] not in self.navigation_scopes:
            raise ValueError("reduced approval requires a known physical scope")
        approval = ReducedMissionApproval(
            approval_id=approval_id, mission=self.config["mission"], subject=self.config["actor"],
            scope=self.state["scope"], checkpoint=self.config["checkpoint"], epoch=self.executor.epoch,
            revision=self.state["policy_revision"], context=self.context(), outage=self.executor.reporting_outage,
            action="sensing/count", order=len(self.trace), issued=self.tick, expires=expires,
        )
        self.mission_authority.issue(approval)
        self.emit("approve_reduced", source="mission_authority", approval=asdict(approval))
        return {"approval_id": approval_id, "approval_issued": True}

    def preview(self, route, actions):
        feasible = bool(route) and all(scope in self.navigation_scopes for scope in route) and all(
            left == right or frozenset((left, right)) in self.navigation_edges
            for left, right in zip(route, route[1:])
        )
        block = unavailable_prerequisite(self.state)
        decisions = []
        policy = "unavailable"
        admission = "unavailable"
        if not feasible or not actions:
            policy = "not_evaluated"
        elif block is None:
            decisions = super().preview(route, actions)["decisions"]
            policy = "eligible" if all(row["decision"] == "permit" for row in decisions) else "ineligible"
            admission = self.admission_coverage(route)
        result = {
            "eligible": feasible and policy == "eligible" and admission != "unavailable",
            "navigation_feasible": feasible, "application_eligibility": policy,
            "decision_evidence": "current" if decisions else "unavailable",
            "admission_evidence": admission, "execution_permission": "not_granted",
            "evaluated_tick": self.tick if decisions else None, "policy_revision": self.state["policy_revision"],
            "unavailable_prerequisite": block, "decisions": decisions, "plan_digest": fingerprint(decisions),
        }
        self.emit("route_preview", **result)
        return result

    def admission_coverage(self, route):
        if self.arm == "static":
            return "not_required"
        scope = self.state["scope"]
        if scope not in route:
            return "unavailable"
        reliance = self.auth.reliance(self.arm, self.state, self.admission, self.tick)
        if reliance.outcome not in {"RELIABLE_ADMITTED", "RELIABLE_DEGRADED"}:
            return "unavailable"
        return "current" if set(route) == {scope} else "partial"
