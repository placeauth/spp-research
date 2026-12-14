"""Targeted unit checks for the shared EXP-001 v0.3 boundaries."""

from __future__ import annotations

from dataclasses import replace
from types import SimpleNamespace
import unittest
from unittest.mock import Mock

from replay import ROOT, load_cases
from corrected_harness import CorrectedSimulation, ReducedTicket


class SharedBoundaryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        _, cls.fixtures, cls.regressions, _ = load_cases()

    def simulation(self, arm="spp", **initial):
        auth = Mock(config=self.fixtures["policy"], identity="unit")
        auth.decision.return_value = {"decision": "permit", "obligations": [], "expires_in": 12}
        auth.reliance.return_value = SimpleNamespace(outcome="RELIABLE_ADMITTED")
        return CorrectedSimulation(auth, arm, initial, self.regressions["navigation_edges"])

    def test_preview_does_not_call_evaluator_without_prerequisites(self):
        for arm in ("spp", "manifest"):
            for fault in ({"clock": False}, {"decision_link": False},
                          {"clock": False, "decision_link": False}):
                with self.subTest(arm=arm, fault=fault):
                    sim = self.simulation(arm, **fault)
                    result = sim.preview(["inventory"], ["sensing/count"])
                    self.assertTrue(result["navigation_feasible"])
                    self.assertEqual(result["application_eligibility"], "unavailable")
                    self.assertEqual(result["execution_permission"], "not_granted")
                    self.assertFalse(result["eligible"])
                    self.assertIsNone(result["evaluated_tick"])
                    sim.auth.decision.assert_not_called()
                    sim.auth.reliance.assert_not_called()

    def test_policy_eligibility_is_separate_from_admission_and_release(self):
        sim = self.simulation()
        result = sim.preview(["inventory"], ["sensing/count"])
        self.assertTrue(result["eligible"])
        self.assertEqual(result["admission_evidence"], "current")
        self.assertEqual(result["execution_permission"], "not_granted")
        self.assertEqual(sim.executor.effects, [])
        sim.auth.reliance.return_value = SimpleNamespace(outcome="BLOCKED")
        result = sim.preview(["inventory"], ["sensing/count"])
        self.assertEqual(result["application_eligibility"], "eligible")
        self.assertEqual(result["admission_evidence"], "unavailable")
        self.assertFalse(result["eligible"])

    def test_clock_failure_at_use_blocks_previously_approved_count(self):
        sim = self.simulation(report_link=False)
        sim.approve_reduced("plan", expires=5)
        ticket = sim.decide("selected", "sensing/count", approval_id="plan")
        self.assertIsInstance(ticket, ReducedTicket)
        sim.state["clock"] = False
        result = sim.executor.consume(
            ticket, tick=2, supervisor=sim.supervisor, restrictions=[], state=sim.state,
            resume=False, pause=None, pause_verified=False,
        )
        self.assertEqual(result["block"], "clock_unavailable")
        self.assertEqual(sim.executor.effects, [])

    def test_duplicate_approval_identity_cannot_reset_revocation(self):
        sim = self.simulation(report_link=False)
        sim.approve_reduced("plan", expires=5)
        sim.mission_authority.revoke("plan")
        with self.assertRaisesRegex(ValueError, "already exists"):
            sim.approve_reduced("plan", expires=7)
        ticket = sim.decide("selected", "sensing/count", approval_id="plan")
        self.assertEqual(sim.executor._reduced_block(ticket, sim.state, 2), "reduced_approval_revoked")

    def test_context_drift_is_checked_at_effect_boundary(self):
        sim = self.simulation(report_link=False)
        sim.approve_reduced("plan", expires=5)
        ticket = sim.decide("selected", "sensing/count", approval_id="plan")
        self.assertIsNone(sim.executor._reduced_block(ticket, sim.state, 1))
        changed = {**sim.state, "controller": "different"}
        self.assertEqual(sim.executor._reduced_block(ticket, changed, 1), "reduced_approval_binding_mismatch")
        self.assertEqual(sim.executor._reduced_block(replace(ticket, action="movement/traverse"), sim.state, 1),
                         "reduced_approval_binding_mismatch")

    def test_new_outage_does_not_use_approval_from_previous_outage(self):
        sim = self.simulation(report_link=False)
        sim.approve_reduced("plan", expires=5)
        sim.apply_state("set", {"report_link": True})
        sim.apply_state("set", {"report_link": False})
        ticket = sim.decide("selected", "sensing/count", approval_id="plan")
        self.assertEqual(sim.executor._reduced_block(ticket, sim.state, 1), "reduced_approval_binding_mismatch")


if __name__ == "__main__":
    unittest.main()
