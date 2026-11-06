from __future__ import annotations

import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import verify_release
from axiom_prompt_kernel.constants import (
    POLICY,
    RISK_BAND_DEFINITIONS,
    RISK_BANDS,
    RISK_WEIGHTS,
)


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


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


class PolicyTests(unittest.TestCase):
    def test_weights_sum_to_100(self) -> None:
        self.assertEqual(sum(RISK_WEIGHTS.values()), 100)

    def test_band_order_is_canonical(self) -> None:
        self.assertEqual(RISK_BANDS, ("MINIMAL", "LOW", "MODERATE", "HIGH", "CRITICAL"))

    def test_band_definitions_cover_zero_through_100(self) -> None:
        covered = []
        for band in RISK_BAND_DEFINITIONS:
            covered.extend(range(band["minimum"], band["maximum"] + 1))
        self.assertEqual(covered, list(range(101)))

    def test_a4_is_forbidden(self) -> None:
        self.assertFalse(POLICY["adaptation"]["a4_allowed"])

    def test_structured_assets_parse(self) -> None:
        for relative in (
            "policies/axiom_elite_v1_4_policy.json",
            "contracts/prompt_kernel_input.schema.json",
            "contracts/prompt_kernel_output.schema.json",
            "contracts/error_contract.schema.json",
            "examples/minimal_pass.json",
        ):
            with self.subTest(relative=relative):
                json.loads((verify_release.ROOT / relative).read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
