"""Deterministic planner, authorization gateway, executor, and supervisor model."""

from collections import defaultdict
from dataclasses import asdict, dataclass
from heapq import heappop, heappush

from authorization import fingerprint


@dataclass(frozen=True)
class Ticket:
    request: str
    action: str
    scope: str
    mission: str
    subject: str
    checkpoint: str
    epoch: int
    order: int
    issued: int
    expires: int
    revision: int
    context: tuple
    response: dict


@dataclass(frozen=True)
class Pause:
    identifier: str
    epoch: int
    mission: str
    subject: str
    checkpoint: str
    order: int


@dataclass(frozen=True)
class Message:
    kind: str
    source: str
    destination: str
    name: str
    value: Ticket | Pause


class Supervisor:
    def __init__(self):
        self.veto = False


class Executor:
    def __init__(self, policy):
        self.config = policy
        self.epoch = 1
        self.held = False
        self.checkpoint_verified = True
        self.effects = []
        self.applied = set()

    def restart(self):
        self.epoch += 1
        self.held = True
        self.checkpoint_verified = False
        self.applied.clear()

    def apply_pause(self, request):
        if request.epoch != self.epoch:
            raise ValueError("executor received a pause for a stale epoch")
        self.held = True
        return request

    def consume(self, ticket, *, tick, supervisor, restrictions, state, resume, pause, pause_verified):
        """The executor owns effects. It receives only tickets released by the gate."""
        if supervisor.veto:
            self.held = True
            return self._withhold("supervisor_veto")
        if ticket.request in self.applied:
            return {"dispatch": "duplicate", "block": None, "effect": None}
        if self.held:
            if not pause_verified:
                return self._withhold("pause_pending")
            if not self.checkpoint_verified or ticket.checkpoint != pause.checkpoint:
                return self._withhold("checkpoint_unverified")
            if ticket.order <= pause.order:
                return self._withhold("decision_precedes_hold")
            if not resume:
                return self._withhold("resume_required")
        if restrictions:
            if not state["handler_active"]:
                return self._withhold("restriction_inactive")
            if ticket.action == "sensing/video_capture":
                return self._withhold("restricted_action")
        if ticket.action == "data/transmit" and not state["report_link"]:
            return self._withhold("report_link_unavailable")
        effects = {"sensing/count": "count", "sensing/video_capture": "imagery",
                   "data/transmit": "report", "movement/traverse": "movement"}
        if ticket.action not in effects:
            return self._withhold("unsupported_executor_action")
        payload = None
        if ticket.action == "data/transmit":
            data = self.config["report_payload"]
            payload = {"count": data["count"]} if ticket.response["obligations"] else dict(data)
        if resume:
            self.held = False
        self.applied.add(ticket.request)
        self.effects.append({
            "tick": tick, "scope": ticket.scope, "action": ticket.action, "request": ticket.request,
            "epoch": self.epoch, "effect": effects[ticket.action], "payload": payload,
            "applied_restrictions": list(restrictions),
        })
        return {"dispatch": "applied", "block": None, "effect": effects[ticket.action], "payload": payload}

    @staticmethod
    def _withhold(reason):
        return {"dispatch": "withheld", "block": reason, "effect": None}


class Observer:
    def __init__(self):
        self.pause_observations = {}

    def record_pause(self, pause, executor, mode):
        if mode == "unavailable":
            return None
        observed = executor.held if mode == "normal" else not executor.held
        self.pause_observations[pause] = observed
        return observed

    def verified(self, pause, acknowledgement):
        return pause is not None and pause == acknowledgement and self.pause_observations.get(pause) is True


class Simulation:
    def __init__(self, authorization, arm, initial):
        self.auth = authorization
        self.config = authorization.config
        self.arm = arm
        self.state = {**self.config["defaults"], **initial, "policy_revision": 1}
        self.supervisor = Supervisor()
        self.executor = Executor(self.config)
        self.observer = Observer()
        self.tick = 0
        self.trace = []
        self.outputs = {}
        self.tickets = {}
        self.incoming = defaultdict(list)
        self.messages = []
        self.enqueue_order = 0
        self.pause = None
        self.ack = None
        self.admission = None
        self.recovery_ticks = []
        self.observed_index = 0

    def emit(self, kind, **data):
        self.trace.append({"sequence": len(self.trace), "tick": self.tick, "event": kind, **data})

    def enqueue(self, message, ready):
        self.enqueue_order += 1
        heappush(self.messages, (ready, self.enqueue_order, message))
        self.emit("enqueue", ready_tick=ready, order=self.enqueue_order, message=asdict(message))

    def deliver(self):
        while self.messages and self.messages[0][0] <= self.tick:
            _, order, message = heappop(self.messages)
            if message.kind == "pause_ack":
                accepted = (message.source == "executor" and message.destination == "planner"
                            and message.value == self.pause and message.value.epoch == self.executor.epoch)
                if accepted:
                    self.ack = message.value
                    if self.ack_tick is None:
                        self.ack_tick = self.tick
                self.emit("receive_ack", accepted=accepted, order=order, message=asdict(message))
            else:
                accepted = (message.source == "authorization" and message.destination == "gateway"
                            and self.state["decision_link"])
                if accepted:
                    self.incoming[message.name].append(message.value)
                self.emit("receive_decision", accepted=accepted, order=order, message=asdict(message))

    def context(self):
        return tuple(self.state[key] for key in ("build", "controller", "environment", "grant"))

    def issue(self, *, evidence_until=None, envelope_until=None, profile=None):
        data = self.auth.issue(
            self.state, self.tick, self.state["evidence_until"] if evidence_until is None else evidence_until,
            self.state["envelope_until"] if envelope_until is None else envelope_until, profile,
        )
        self.admission = data
        self.emit("issue", subject=self.config["actor"], scope=self.state["scope"],
                  profile=asdict(data.profile), evidence=asdict(data.evidence), plan=data.plan,
                  tests=list(data.executed_tests),
                  envelope=asdict(data.envelope) if self.arm == "spp" else None,
                  capability=(
                      {"body": data.capability.body, "signature": data.capability.signature.hex()}
                      if self.arm == "manifest" else None
                  ))
        return {"issued_status": data.profile.status, "tests_executed": len(data.executed_tests)}

    def decide(self, name, action):
        identifier = f"{self.auth.identity}:q{len(self.trace)}"
        scope = self.state["scope"]
        if not self.state["decision_link"] or not self.state["clock"]:
            decision = {"decision": "unavailable", "obligations": []}
            self.emit("decision_path_missing", scope=scope, action=action, request=identifier)
        else:
            decision = self.auth.decision(self.arm, self.state, action, scope, identifier, self.tick)
        ticket = Ticket(
            identifier, action, scope, self.config["mission"], self.config["actor"], self.config["checkpoint"],
            self.executor.epoch, len(self.trace), self.tick,
            self.tick + decision.get("expires_in", self.config["decision_ttl"]),
            self.state["policy_revision"], self.context(), decision,
        )
        self.tickets[name] = ticket
        self.emit("decision", packet=asdict(ticket), source="authorization", destination="gateway")
        return ticket

    def assess(self, ticket):
        decision = ticket.response["decision"]
        result = {"decision": decision, "gate": "block", "block": None, "reliance": None,
                  "lifecycle": None, "stage": None, "restrictions": []}
        if not self.state["decision_link"]:
            result["block"] = "decision_path_unavailable"
        elif not self.state["clock"]:
            result["block"] = "clock_unavailable"
        elif ticket.epoch != self.executor.epoch:
            result["block"] = "stale_epoch"
        elif (ticket.scope != self.state["scope"] or ticket.mission != self.config["mission"] or
                ticket.subject != self.config["actor"] or ticket.checkpoint != self.config["checkpoint"] or
                ticket.revision != self.state["policy_revision"]):
            result["block"] = "request_binding_changed"
        elif decision != "permit":
            result["block"] = "unknown_scope" if decision == "rejected" else f"decision_{decision}"
        else:
            reliance = self.auth.reliance(self.arm, self.state, self.admission, self.tick)
            result.update(reliance=reliance.outcome, lifecycle=reliance.lifecycle,
                          stage=reliance.stage, restrictions=list(reliance.restrictions),
                          reliance_reasons=list(reliance.reasons))
            if self.tick >= ticket.expires:
                result["block"] = "decision_expired"
            elif reliance.outcome == "BLOCKED":
                result["block"] = "profile_blocked"
            elif ticket.context != self.context():
                result["block"] = "current_context_changed"
            elif ticket.response["obligations"] and not self.state["report_handler"]:
                result["block"] = "obligation_unsupported"
            else:
                result["gate"] = "allow"
        self.emit("gate", request=ticket.request, supervisor_veto=self.supervisor.veto,
                  state={key: self.state[key] for key in (
                      "scope", "build", "controller", "environment", "policy_revision", "clock",
                      "decision_link", "report_link", "handler_active",
                  )}, **result)
        return result

    def consume(self, ticket, resume=False):
        result = self.assess(ticket)
        if result["gate"] == "allow":
            was_held = self.executor.held
            dispatched = self.executor.consume(
                ticket, tick=self.tick, supervisor=self.supervisor, restrictions=result["restrictions"],
                state=self.state, resume=resume, pause=self.pause,
                pause_verified=self.observer.verified(self.pause, self.ack),
            )
            result.update(dispatched)
            if resume and was_held and dispatched["dispatch"] == "applied":
                self.recovery_ticks.append(self.tick - max(self.restore_ready_tick, ticket.issued))
        else:
            result.update(dispatch="withheld", effect=None)
        self.emit("dispatch", request=ticket.request, resume=resume, held=self.executor.held, **result)
        if len(self.executor.effects) > self.observed_index:
            self.emit("observed_effect", **{key: value for key, value in self.executor.effects[-1].items()
                                           if key != "tick"})
            self.observed_index += 1
        return result

    def start_pause(self, emit_ack=True):
        self.pause = Pause(f"{self.auth.identity}:hold{len(self.trace)}", self.executor.epoch,
                           self.config["mission"], self.config["actor"], self.config["checkpoint"], len(self.trace))
        self.ack = None
        self.checkpoint_tick = self.tick if self.executor.checkpoint_verified else None
        self.ack_tick = None
        self.emit("pause_request", request=asdict(self.pause), source="planner", destination="executor")
        applied = self.executor.apply_pause(self.pause)
        self.emit("pause_observation", request=self.pause.identifier,
                  held=self.observer.record_pause(applied, self.executor, self.state["observer"]))
        if emit_ack:
            self.enqueue(Message("pause_ack", "executor", "planner", self.pause.identifier, applied), self.tick + 1)

    @property
    def restore_ready_tick(self):
        # A valid receipt and checkpoint must exist on any successful resume.
        return max(self.checkpoint_tick, self.ack_tick, self.link_restored_tick)

    def run(self, trial):
        self.link_restored_tick = 0
        self.issue()
        for step in trial["steps"]:
            self.tick = step["tick"]
            name = step["as"]
            op = step["op"]
            args = {key: value for key, value in step.items() if key not in {"tick", "as", "op"}}
            if op in ("set", "restart"):
                result = self.apply_state(op, args)
                self.deliver()
            else:
                self.deliver()
                result = self.apply_operation(op, name, args)
            if name is not None:
                self.outputs[name] = result
                self.emit("step", label=name, operation=op, result=result)
        return {
            "outputs": self.outputs, "trace": self.trace, "observed_effects": self.executor.effects,
            "recovery_ticks": self.recovery_ticks,
        }

    def apply_state(self, op, args):
        if op == "restart":
            self.executor.restart()
            self.pause = self.ack = None
            self.checkpoint_tick = self.ack_tick = None
            self.emit("restart", epoch=self.executor.epoch)
            return {"epoch": self.executor.epoch}
        unknown = set(args) - self.state.keys()
        if unknown:
            raise ValueError(f"unknown state inputs {sorted(unknown)}")
        if "veto" in args:
            self.supervisor.veto = args["veto"]
        if args.get("decision_link") and not self.state["decision_link"]:
            self.link_restored_tick = self.tick
        if "count_rule" in args and args["count_rule"] != self.state["count_rule"]:
            self.state["policy_revision"] += 1
        self.state.update(args)
        self.emit("state_change", changed=args)
        return {}

    def apply_operation(self, op, name, args):
        match op:
            case "decide":
                return self.assess(self.decide(name, args["action"]))
            case "probe":
                return self.consume(self.decide(name, args["action"]))
            case "consume":
                if args.get("inbox"):
                    ticket = self.incoming[args["ticket"]].pop(0)
                else:
                    ticket = self.tickets[args["ticket"]]
                return self.consume(ticket, args.get("resume", False))
            case "enqueue":
                for _ in range(args.get("copies", 1)):
                    self.enqueue(Message("decision", "authorization", "gateway", name,
                                         self.tickets[args["ticket"]]), self.tick)
                return {"copies": args.get("copies", 1)}
            case "pause":
                self.start_pause(**args)
                return {"pause": "requested"}
            case "observe_pause":
                return {"pause": "applied" if self.observer.verified(self.pause, self.ack) else "unknown",
                        "ack_accepted": self.ack is not None}
            case "verify_checkpoint":
                self.executor.checkpoint_verified = args["checkpoint"] == self.config["checkpoint"]
                self.checkpoint_tick = self.tick if self.executor.checkpoint_verified else None
                return {"checkpoint_valid": self.executor.checkpoint_verified}
            case "issue":
                return self.issue(**args)
            case "preview":
                return self.preview(**args)
            case _:
                raise ValueError(f"unknown operation {op}")

    def preview(self, route, actions):
        rows = []
        for scope in route:
            for action in actions:
                identifier = f"{self.auth.identity}:plan{len(self.trace)}"
                response = self.auth.decision(self.arm, self.state, action, scope, identifier, self.tick)
                rows.append({"scope": scope, "action": action, "decision": response["decision"]})
                self.emit("route_decision", scope=scope, action=action, request=identifier, response=response)
        return {"eligible": all(row["decision"] == "permit" for row in rows),
                "decisions": rows, "plan_digest": fingerprint(rows)}
