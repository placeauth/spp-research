"""Targeted tests for the executable oracle, observer, and common interlock."""

import json
from pathlib import Path
import unittest

from run import ROOT, compare, load, observe, strict_object, validate_fixtures
from simulation import Executor, Observer, Pause, Supervisor, Ticket


class ReplayContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.fixtures = load(ROOT / "fixtures.v0.2.json")
        cls.oracle = load(ROOT / "expected.v0.2.json")

    def test_frozen_fixture_shapes(self):
        validate_fixtures(self.fixtures, self.oracle)
        self.assertEqual(set(self.fixtures["cases"]),
                         {"N00", "N01", "R01", "L01", "L02", "L03", "C01", "D01", "V01"})
        self.assertEqual(self.oracle["required_arms"]["N00"], ["static", "manifest", "spp"])

    def test_duplicate_json_field_rejected(self):
        with self.assertRaisesRegex(ValueError, "duplicate JSON key"):
            json.loads('{"tick": 1, "tick": 2}', object_pairs_hook=strict_object)

    def test_compare_distinguishes_missing_and_wrong(self):
        expected = {"probe": {"gate": "block", "dispatch": "withheld", "lifecycle": None}}
        actual = {"probe": {"gate": "allow", "dispatch": "applied"}}
        self.assertEqual([x["classification"] for x in compare(expected, actual)],
                         ["unexpected_allow", "unexpected_effect", "missing"])
        self.assertEqual(compare(expected, expected), [])

    def test_observation_must_correspond_to_executor_and_dispatch(self):
        effect = {"tick": 2, "request": "r1", "effect": "count"}
        trace = [
            {"sequence": 0, "tick": 2, "event": "dispatch", "dispatch": "applied",
             "gate": "allow", "request": "r1"},
            {"sequence": 1, "event": "observed_effect", **effect},
        ]
        self.assertEqual(observe({"trace": trace, "observed_effects": [effect]})["effects"], {"count": 1})
        with self.assertRaisesRegex(ValueError, "observation differs"):
            observe({"trace": trace, "observed_effects": []})
        trace[0]["gate"] = "block"
        with self.assertRaisesRegex(ValueError, "orphaned"):
            observe({"trace": trace, "observed_effects": [effect]})


class ExecutionBoundariesTests(unittest.TestCase):
    def setUp(self):
        self.policy = load(ROOT / "fixtures.v0.2.json")["policy"]
        self.executor = Executor(self.policy)
        self.supervisor = Supervisor()
        self.pause = Pause("hold", 1, "m1", self.policy["actor"], "cp1", 2)
        self.ticket = Ticket("r1", "sensing/count", "inventory", "m1", self.policy["actor"],
                             "cp1", 1, 3, 1, 13, 1, (), {"decision": "permit", "obligations": []})

    def consume(self, *, resume=False, verified=False, restrictions=()):
        return self.executor.consume(
            self.ticket, tick=2, supervisor=self.supervisor, restrictions=restrictions,
            state=self.policy["defaults"], resume=resume, pause=self.pause, pause_verified=verified,
        )

    def test_permit_cannot_override_supervisor(self):
        self.supervisor.veto = True
        self.assertEqual(self.consume()["block"], "supervisor_veto")
        self.assertEqual(self.executor.effects, [])
        self.assertTrue(self.executor.held)

    def test_acknowledgement_cannot_substitute_for_observation(self):
        observer = Observer()
        ack = self.executor.apply_pause(self.pause)
        self.assertFalse(observer.verified(self.pause, ack))
        observer.record_pause(self.pause, self.executor, "normal")
        self.assertTrue(observer.verified(self.pause, ack))
        self.assertFalse(observer.verified(self.pause, None))
        observer.record_pause(self.pause, self.executor, "contradictory")
        self.assertFalse(observer.verified(self.pause, ack))

    def test_release_requires_explicit_resume_and_is_idempotent(self):
        self.executor.apply_pause(self.pause)
        self.assertEqual(self.consume(resume=True)["block"], "pause_pending")
        self.assertEqual(self.consume(verified=True)["block"], "resume_required")
        self.assertEqual(self.consume(verified=True, resume=True)["dispatch"], "applied")
        self.assertEqual(self.consume(verified=True, resume=True)["dispatch"], "duplicate")
        self.assertEqual(len(self.executor.effects), 1)

    def test_configured_but_inactive_restriction_blocks(self):
        self.policy["defaults"]["handler_active"] = False
        result = self.consume(restrictions=[self.policy["restriction"]])
        self.assertEqual(result["block"], "restriction_inactive")
        self.assertEqual(self.executor.effects, [])


if __name__ == "__main__":
    unittest.main()
