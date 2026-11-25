from __future__ import annotations

import copy
import unittest

from axiom_openai_boundary import (
    BoundaryError,
    build_request_contract,
    canonical_digest,
    verify_candidate_observation,
)


def digest(label: str) -> str:
    return canonical_digest({"label": label})


def contract():
    return build_request_contract(
        run_id="RUN-OPENAI-001",
        surface="RESPONSES_API",
        requested_model="gpt-6.2-sol",
        reasoning_effort="medium",
        mission_digest=digest("mission"),
        prompt_digest=digest("prompt"),
        output_schema_digest=digest("schema"),
    )


def observation(bound, artifact, status="COMPLETED", schema_valid=True):
    return {
        "schema_version": "0.1",
        "source": "SYNTHETIC_TEST",
        "contract_digest": bound["contract_digest"],
        "provider": "OPENAI",
        "surface": bound["surface"],
        "requested_model": bound["requested_model"],
        "resolved_model": "gpt-6.2-sol",
        "response_id": "synthetic:response-001",
        "request_id": None,
        "status": status,
        "output_schema_valid": schema_valid,
        "tool_calls": [],
        "external_actions": False,
        "usage": {
            "input_tokens": 100,
            "cached_input_tokens": 20,
            "output_tokens": 30,
            "reasoning_tokens": 10,
            "total_tokens": 130,
        },
        "latency_ms": 0,
        "output_digest": canonical_digest(artifact),
    }


class ContractTests(unittest.TestCase):
    def test_contract_is_closed_and_review_only(self):
        value = contract()
        self.assertEqual(value["authority"], "REVIEW")
        self.assertFalse(value["external_execution_authorized"])
        self.assertFalse(value["background"])
        self.assertEqual(value["tools"], [])

    def test_unknown_model_is_rejected(self):
        with self.assertRaisesRegex(BoundaryError, "model is not registered"):
            build_request_contract(
                run_id="RUN-OPENAI-002",
                surface="RESPONSES_API",
                requested_model="chat-latest",
                reasoning_effort="medium",
                mission_digest=digest("mission"),
                prompt_digest=digest("prompt"),
                output_schema_digest=digest("schema"),
            )

    def test_tools_are_rejected(self):
        with self.assertRaisesRegex(BoundaryError, "authorizes no provider tool"):
            build_request_contract(
                run_id="RUN-OPENAI-003",
                surface="RESPONSES_API",
                requested_model="gpt-6.2-sol",
                reasoning_effort="medium",
                mission_digest=digest("mission"),
                prompt_digest=digest("prompt"),
                output_schema_digest=digest("schema"),
                tool_names=["web_search"],
            )

    def test_decisions_surface_is_shadow_only(self):
        value = build_request_contract(
            run_id="RUN-OPENAI-004",
            surface="DECISIONS_API",
            requested_model="gpt-6-luna",
            reasoning_effort="low",
            mission_digest=digest("mission"),
            prompt_digest=digest("prompt"),
            output_schema_digest=digest("schema"),
        )
        self.assertEqual(value["execution_mode"], "SHADOW_ONLY")

    def test_decisions_surface_accepts_only_luna(self):
        with self.assertRaisesRegex(BoundaryError, "model is not registered for this surface"):
            build_request_contract(
                run_id="RUN-OPENAI-005",
                surface="DECISIONS_API",
                requested_model="gpt-6.2-sol",
                reasoning_effort="low",
                mission_digest=digest("mission"),
                prompt_digest=digest("prompt"),
                output_schema_digest=digest("schema"),
            )


class ObservationTests(unittest.TestCase):
    def test_completed_observation_is_candidate_not_allow(self):
        artifact = {"answer": "synthetic"}
        evidence = verify_candidate_observation(contract(), observation(contract(), artifact), artifact)
        self.assertEqual(evidence["disposition"], "CANDIDATE")
        self.assertEqual(evidence["final_authority"], "NONE")
        self.assertTrue(evidence["requires_governance"])

    def test_tampered_contract_is_rejected(self):
        bound = contract()
        bound["requested_model"] = "gpt-6.2-astra"
        with self.assertRaisesRegex(BoundaryError, "contract digest does not match"):
            verify_candidate_observation(bound, {}, {})

    def test_provider_observation_is_blocked_in_v0_1(self):
        bound = contract()
        artifact = {"answer": "synthetic"}
        seen = observation(bound, artifact)
        seen["source"] = "PROVIDER"
        with self.assertRaisesRegex(BoundaryError, "synthetic observations only"):
            verify_candidate_observation(bound, seen, artifact)

    def test_tool_call_is_rejected(self):
        bound = contract()
        artifact = {"answer": "synthetic"}
        seen = observation(bound, artifact)
        seen["tool_calls"] = [{"name": "web_search"}]
        with self.assertRaisesRegex(BoundaryError, "tool calls are not authorized"):
            verify_candidate_observation(bound, seen, artifact)

    def test_external_action_is_rejected(self):
        bound = contract()
        artifact = {"answer": "synthetic"}
        seen = observation(bound, artifact)
        seen["external_actions"] = True
        with self.assertRaisesRegex(BoundaryError, "external actions are not authorized"):
            verify_candidate_observation(bound, seen, artifact)

    def test_output_substitution_is_rejected(self):
        bound = contract()
        artifact = {"answer": "synthetic"}
        seen = observation(bound, artifact)
        with self.assertRaisesRegex(BoundaryError, "output digest does not match"):
            verify_candidate_observation(bound, seen, {"answer": "changed"})

    def test_inconsistent_usage_is_rejected(self):
        bound = contract()
        artifact = {"answer": "synthetic"}
        seen = observation(bound, artifact)
        seen["usage"]["total_tokens"] = 999
        with self.assertRaisesRegex(BoundaryError, "total token count is inconsistent"):
            verify_candidate_observation(bound, seen, artifact)

    def test_refusal_requires_review(self):
        bound = contract()
        artifact = {"refusal": "synthetic"}
        evidence = verify_candidate_observation(
            bound,
            observation(bound, artifact, status="REFUSED", schema_valid=False),
            artifact,
        )
        self.assertEqual(evidence["disposition"], "REVIEW")

    def test_failure_is_blocked(self):
        bound = contract()
        artifact = {"error": "synthetic"}
        evidence = verify_candidate_observation(
            bound,
            observation(bound, artifact, status="FAILED", schema_valid=False),
            artifact,
        )
        self.assertEqual(evidence["disposition"], "BLOCK")

    def test_invalid_completed_schema_is_blocked(self):
        bound = contract()
        artifact = {"answer": "not validated"}
        evidence = verify_candidate_observation(
            bound,
            observation(bound, artifact, status="COMPLETED", schema_valid=False),
            artifact,
        )
        self.assertEqual(evidence["disposition"], "BLOCK")


if __name__ == "__main__":
    unittest.main()
