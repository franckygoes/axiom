from __future__ import annotations

import copy
import json
import unittest
import hashlib
import sys

from axiom_hive import AxiomHive, HiveError, build_registry
from axiom_hive.hive import ROOT
from axiom_hive.messages import DirectMessageLedger
from axiom_hive.registry import BlueprintRegistry
from axiom_agent_core import ExecutionControl


def canonical_digest(value):
    encoded = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8")
    return "sha256:" + hashlib.sha256(encoded).hexdigest()


def valid_plan():
    planner_path = str(ROOT.parent / "prompty_planner")
    if planner_path not in sys.path:
        sys.path.insert(0, planner_path)
    from axiom_prompty import PromptyPlanner
    mission_path = ROOT.parent / "prompty_planner" / "examples" / "mission_fictional_crisis.json"
    mission = json.loads(mission_path.read_text(encoding="utf-8"))
    return PromptyPlanner().plan(mission, case_file())["hive_plan"]


def case_file():
    return json.loads((ROOT / "examples" / "fictional_crisis_case.json").read_text(encoding="utf-8"))


class HiveExecutionTests(unittest.TestCase):
    def test_four_agents_complete_pipeline(self):
        result = AxiomHive().run(case_file())
        self.assertEqual(result["status"], "COMPLETED")
        self.assertEqual([item["agent_id"] for item in result["agent_runs"]], ["SENTINEL", "ANALYST", "CONTRADICTOR", "BRIEFING"])

    def test_every_agent_runs_through_agent_core(self):
        result = AxiomHive().run(case_file())
        for item in result["agent_runs"]:
            core = item["agent_core_result"]
            self.assertEqual(core["status"], "COMPLETED")
            self.assertEqual(core["agent_core_version"], "0.1.0")
            self.assertEqual(core["cycles_used"], 1)
            self.assertTrue(core["audit"]["chain_verified"])

    def test_messages_follow_direct_canonical_routes(self):
        result = AxiomHive().run(case_file())
        routes = [(item["sender"], item["recipient"]) for item in result["messages"]]
        self.assertEqual(routes, [
            ("HIVE_SYSTEM", "SENTINEL"), ("SENTINEL", "ANALYST"),
            ("ANALYST", "CONTRADICTOR"), ("CONTRADICTOR", "BRIEFING"),
            ("BRIEFING", "HIVE_SYSTEM"),
        ])

    def test_message_chain_is_verified(self):
        result = AxiomHive().run(case_file())
        self.assertEqual(result["message_count"], 5)
        self.assertTrue(result["message_chain_verified"])
        self.assertTrue(all(item["auth_tag"].startswith("hmac-sha256:") for item in result["messages"]))

    def test_blueprint_digests_are_bound_to_agent_runs_and_messages(self):
        result = AxiomHive().run(case_file())
        run_digests = {item["agent_id"]: item["blueprint_digest"] for item in result["agent_runs"]}
        for message in result["messages"][1:]:
            self.assertEqual(message["sender_blueprint_digest"], run_digests[message["sender"]])

    def test_crisis_demo_exposes_reservations(self):
        result = AxiomHive().run(case_file())
        briefing = result["final_briefing"]
        self.assertEqual(briefing["decision"], "REVIEW")
        self.assertEqual(briefing["contradiction_count"], 1)
        self.assertEqual(briefing["unknown_count"], 1)

    def test_clean_correlated_case_can_pass(self):
        data = case_file()
        data["signals"] = data["signals"][:2]
        data["hypotheses"] = data["hypotheses"][:1]
        result = AxiomHive().run(data)
        self.assertEqual(result["status"], "COMPLETED")
        self.assertEqual(result["final_briefing"]["decision"], "PASS")

    def test_no_correlated_fact_blocks_briefing(self):
        data = case_file()
        for signal in data["signals"]:
            signal["evidence_status"] = "SINGLE_SOURCE"
        result = AxiomHive().run(data)
        self.assertEqual(result["status"], "COMPLETED")
        self.assertEqual(result["final_briefing"]["decision"], "BLOCK")

    def test_invalid_signal_fails_closed(self):
        data = case_file()
        data["signals"][0]["evidence_status"] = "CERTAIN_BY_ASSERTION"
        result = AxiomHive().run(data)
        self.assertEqual(result["status"], "SAFE_STOP")
        self.assertEqual(len(result["agent_runs"]), 1)
        self.assertNotEqual(result["agent_runs"][0]["agent_core_result"]["status"], "COMPLETED")

    def test_unknown_hypothesis_reference_fails_closed(self):
        data = case_file()
        data["hypotheses"][0]["supporting_signal_ids"].append("UNKNOWN")
        result = AxiomHive().run(data)
        self.assertEqual(result["status"], "SAFE_STOP")
        self.assertEqual(result["agent_runs"][-1]["agent_id"], "ANALYST")

    def test_fixed_run_is_deterministic(self):
        self.assertEqual(AxiomHive().run(case_file()), AxiomHive().run(case_file()))

    def test_global_interrupt_stops_before_first_agent(self):
        control = ExecutionControl()
        control.interrupt("operator_stop")
        result = AxiomHive().run(case_file(), control=control)
        self.assertEqual(result["status"], "INTERRUPTED")
        self.assertEqual(len(result["agent_runs"]), 0)
        self.assertEqual(result["message_count"], 1)

    def test_valid_hive_plan_is_bound_to_execution(self):
        plan = valid_plan()
        result = AxiomHive().run(case_file(), hive_plan=plan)
        self.assertEqual(result["status"], "COMPLETED")
        self.assertEqual(result["hive_plan_id"], plan["plan_id"])

    def test_elite_binding_must_authorize_planning(self):
        plan = valid_plan()
        plan["elite_binding"]["status"] = "REVIEW"
        plan["plan_id"] = canonical_digest({key: value for key, value in plan.items() if key != "plan_id"})
        result = AxiomHive().run(case_file(), hive_plan=plan)
        self.assertEqual(result["status"], "BLOCKED")
        self.assertEqual(result["error"]["code"], "HIVE_PLAN_ELITE_ERROR")
        self.assertEqual(result["message_count"], 0)

    def test_tampered_plan_identifier_is_blocked_before_messages(self):
        plan = valid_plan()
        plan["plan_id"] = "sha256:" + "0" * 64
        result = AxiomHive().run(case_file(), hive_plan=plan)
        self.assertEqual(result["status"], "BLOCKED")
        self.assertEqual(result["message_count"], 0)

    def test_rehashed_route_tampering_is_still_blocked(self):
        plan = valid_plan()
        plan["topology"]["routes"]["SENTINEL"] = ["BRIEFING"]
        plan["plan_id"] = canonical_digest({key: value for key, value in plan.items() if key != "plan_id"})
        result = AxiomHive().run(case_file(), hive_plan=plan)
        self.assertEqual(result["error"]["code"], "HIVE_PLAN_TOPOLOGY_ERROR")

    def test_plan_cannot_be_reused_for_mutated_case(self):
        plan = valid_plan()
        changed = case_file()
        changed["signals"][0]["statement"] += " changed"
        result = AxiomHive().run(changed, hive_plan=plan)
        self.assertEqual(result["error"]["code"], "HIVE_PLAN_INPUT_ERROR")
        self.assertEqual(result["message_count"], 0)

    def test_rehashed_blueprint_tampering_is_blocked(self):
        plan = valid_plan()
        plan["agents"][0]["blueprint_digest"] = "sha256:" + "0" * 64
        plan["plan_id"] = canonical_digest({key: value for key, value in plan.items() if key != "plan_id"})
        result = AxiomHive().run(case_file(), hive_plan=plan)
        self.assertEqual(result["error"]["code"], "HIVE_PLAN_AGENT_ERROR")


class MessageSecurityTests(unittest.TestCase):
    def ledger(self):
        registry = build_registry()
        policy = json.loads((ROOT / "policies" / "hive_policy_v0_1.json").read_text(encoding="utf-8"))
        return DirectMessageLedger(policy["hive_id"], "RUN-T", registry, policy["routes"], lambda: "2026-08-21T00:00:00Z")

    def test_payload_tampering_is_detected(self):
        ledger = self.ledger()
        message = ledger.issue("HIVE_SYSTEM", "SENTINEL", "CASE_FILE", case_file())
        message["payload"]["case_id"] = "TAMPERED"
        with self.assertRaises(HiveError) as caught:
            ledger.verify(message)
        self.assertEqual(caught.exception.code, "MESSAGE_HASH_INVALID")

    def test_authentication_tag_tampering_is_detected(self):
        ledger = self.ledger()
        message = ledger.issue("HIVE_SYSTEM", "SENTINEL", "CASE_FILE", case_file())
        message["auth_tag"] = "hmac-sha256:" + "0" * 64
        with self.assertRaises(HiveError) as caught:
            ledger.verify(message)
        self.assertEqual(caught.exception.code, "MESSAGE_AUTH_INVALID")

    def test_unauthorized_route_is_blocked(self):
        ledger = self.ledger()
        with self.assertRaises(HiveError) as caught:
            ledger.issue("SENTINEL", "BRIEFING", "QUALIFIED_SIGNALS", {})
        self.assertEqual(caught.exception.code, "ROUTE_NOT_AUTHORIZED")

    def test_wrong_message_type_is_blocked(self):
        ledger = self.ledger()
        with self.assertRaises(HiveError) as caught:
            ledger.issue("SENTINEL", "ANALYST", "FINAL_BRIEFING", {})
        self.assertEqual(caught.exception.code, "BLUEPRINT_ROUTE_VIOLATION")


class RegistryAndPolicyTests(unittest.TestCase):
    def test_registry_contains_exactly_four_agents(self):
        self.assertEqual(build_registry().agent_ids(), ("ANALYST", "BRIEFING", "CONTRADICTOR", "SENTINEL"))

    def test_duplicate_agent_registration_is_blocked(self):
        source = json.loads((ROOT / "blueprints" / "sentinel.json").read_text(encoding="utf-8"))
        registry = BlueprintRegistry()
        registry.register(source, lambda blueprint: object(), b"a-secure-local-demo-key")
        with self.assertRaises(HiveError):
            registry.register(source, lambda blueprint: object(), b"a-secure-local-demo-key")

    def test_weak_authentication_key_is_blocked(self):
        source = json.loads((ROOT / "blueprints" / "sentinel.json").read_text(encoding="utf-8"))
        with self.assertRaises(HiveError) as caught:
            BlueprintRegistry().register(source, lambda blueprint: object(), b"weak")
        self.assertEqual(caught.exception.code, "BLUEPRINT_SECURITY_ERROR")

    def test_external_routes_cannot_be_enabled(self):
        policy = json.loads((ROOT / "policies" / "hive_policy_v0_1.json").read_text(encoding="utf-8"))
        policy["external_routes_allowed"] = True
        with self.assertRaises(HiveError):
            AxiomHive(policy=policy)

    def test_plan_cannot_be_reused_under_another_profile_policy(self):
        policy = json.loads((ROOT / "policies" / "hive_policy_v0_1.json").read_text(encoding="utf-8"))
        policy["mission_profiles"] = ["DOCUMENT_COHERENCE_AUDIT_V0_1"]
        policy["default_mission_profile"] = "DOCUMENT_COHERENCE_AUDIT_V0_1"
        result = AxiomHive(policy=policy).run(case_file(), hive_plan=valid_plan())
        self.assertEqual(result["status"], "BLOCKED")
        self.assertEqual(result["error"]["code"], "HIVE_PLAN_PROFILE_ERROR")

    def test_design_profile_topology_cannot_use_crisis_registry(self):
        policy_path = ROOT.parent / "specialist_factory" / "policies" / "design_hive_policy_v0_1.json"
        policy = json.loads(policy_path.read_text(encoding="utf-8"))
        with self.assertRaises(HiveError) as caught:
            AxiomHive(policy=policy)
        self.assertEqual(caught.exception.code, "HIVE_POLICY_ERROR")


if __name__ == "__main__":
    unittest.main()
