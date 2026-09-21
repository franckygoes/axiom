from __future__ import annotations

import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import verify_release
from axiom_agent_core.constants import (
    ALLOWED_SIDE_EFFECTS,
    MAXIMUM_CYCLES_LIMIT,
    MAXIMUM_RETRIES_LIMIT,
    POLICY,
    STATES,
    TRANSITIONS,
)
from axiom_agent_core.local_tools import build_local_registry


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def canonical_digest(value) -> str:
    encoded = json.dumps(
        value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False
    ).encode("utf-8")
    return "sha256:" + hashlib.sha256(encoded).hexdigest()


class ManifestTests(unittest.TestCase):
    def make_release(self, payload: bytes = b"valid") -> Path:
        holder = tempfile.TemporaryDirectory()
        self.addCleanup(holder.cleanup)
        root = Path(holder.name)
        (root / "payload.txt").write_bytes(payload)
        (root / "MANIFEST_SHA256.txt").write_text(
            "%s  ./payload.txt\n" % digest(payload), encoding="utf-8"
        )
        return root

    def test_valid_manifest(self) -> None:
        root = self.make_release()
        with patch.object(verify_release, "ROOT", root):
            self.assertEqual(verify_release.verify_manifest(), 1)

    def test_modified_file_is_rejected(self) -> None:
        root = self.make_release()
        (root / "payload.txt").write_bytes(b"modified")
        with patch.object(verify_release, "ROOT", root):
            with self.assertRaisesRegex(AssertionError, "Manifest mismatch"):
                verify_release.verify_manifest()

    def test_missing_file_is_rejected(self) -> None:
        root = self.make_release()
        (root / "payload.txt").unlink()
        with patch.object(verify_release, "ROOT", root):
            with self.assertRaisesRegex(AssertionError, "Manifest mismatch"):
                verify_release.verify_manifest()

    def test_unlisted_file_is_rejected(self) -> None:
        root = self.make_release()
        (root / "extra.txt").write_text("extra", encoding="utf-8")
        with patch.object(verify_release, "ROOT", root):
            with self.assertRaisesRegex(AssertionError, "Manifest coverage mismatch"):
                verify_release.verify_manifest()


class PolicyAndAssetTests(unittest.TestCase):
    def test_structured_assets_parse(self) -> None:
        for relative in (
            "policies/agent_core_policy_v0_1.json",
            "contracts/agent_blueprint.schema.json",
            "contracts/execution_plan.schema.json",
            "contracts/prompt_kernel_agent_packet.schema.json",
            "contracts/execution_result.schema.json",
            "examples/prompt_kernel_packet.json",
            "examples/local_note_blueprint.json",
            "examples/local_note_plan.json",
        ):
            with self.subTest(relative=relative):
                json.loads((verify_release.ROOT / relative).read_text(encoding="utf-8"))

    def test_transition_graph_covers_known_states(self) -> None:
        self.assertEqual(set(TRANSITIONS), set(STATES))
        self.assertTrue(all(target in STATES for targets in TRANSITIONS.values() for target in targets))

    def test_external_actions_are_disabled(self) -> None:
        self.assertFalse(POLICY["execution"]["external_actions_allowed"])
        self.assertNotIn("EXTERNAL", ALLOWED_SIDE_EFFECTS)

    def test_global_budgets_are_bounded(self) -> None:
        self.assertEqual(MAXIMUM_CYCLES_LIMIT, 100)
        self.assertEqual(MAXIMUM_RETRIES_LIMIT, 3)

    def test_example_plan_is_bound_to_exact_packet(self) -> None:
        packet = json.loads((verify_release.ROOT / "examples/prompt_kernel_packet.json").read_text())
        plan = json.loads((verify_release.ROOT / "examples/local_note_plan.json").read_text())
        self.assertEqual(plan["compilation_id"], packet["compilation_id"])
        self.assertEqual(plan["prompt_packet_digest"], canonical_digest(packet))

    def test_builtin_actions_have_no_side_effect(self) -> None:
        registry = build_local_registry()
        for name in registry.names():
            self.assertEqual(registry.resolve(name).side_effect, "NONE")


if __name__ == "__main__":
    unittest.main()
