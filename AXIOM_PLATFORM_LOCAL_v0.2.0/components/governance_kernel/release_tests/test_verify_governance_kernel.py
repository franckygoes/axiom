from __future__ import annotations

import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import verify_release


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


class ManifestVerificationTests(unittest.TestCase):
    def make_release(self, payload: bytes = b"valid") -> Path:
        holder = tempfile.TemporaryDirectory()
        self.addCleanup(holder.cleanup)
        root = Path(holder.name)
        (root / "payload.txt").write_bytes(payload)
        (root / "MANIFEST_SHA256.txt").write_text(
            f"{digest(payload)}  ./payload.txt\n", encoding="utf-8"
        )
        return root

    def test_valid_manifest_passes(self) -> None:
        root = self.make_release()
        with patch.object(verify_release, "ROOT", root):
            self.assertEqual(verify_release.verify_manifest(), 1)

    def test_modified_file_is_rejected(self) -> None:
        root = self.make_release()
        (root / "payload.txt").write_bytes(b"tampered")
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
        (root / "unlisted.txt").write_bytes(b"not covered")
        with patch.object(verify_release, "ROOT", root):
            with self.assertRaisesRegex(AssertionError, "Manifest coverage mismatch"):
                verify_release.verify_manifest()


class PolicyProvenanceTests(unittest.TestCase):
    def make_release(self) -> Path:
        holder = tempfile.TemporaryDirectory()
        self.addCleanup(holder.cleanup)
        root = Path(holder.name)
        (root / "profiles").mkdir()
        (root / "data").mkdir()
        pairs = {
            "LINKEDIN_PROMPTS_BUSINESS_POST_v1.2.yaml": (
                "linkedin_business_post_policy_v1.2.json",
                b"profile: linkedin\n",
            ),
            "GOUVERNANCE_PUBLICATION_v1.1.yaml": (
                "governance_publication_v1.1.json",
                b"policy: governance\n",
            ),
        }
        for source_name, (mirror_name, payload) in pairs.items():
            (root / "profiles" / source_name).write_bytes(payload)
            (root / "data" / mirror_name).write_text(
                json.dumps({"source_sha256": digest(payload)}), encoding="utf-8"
            )
        return root

    def test_policy_provenance_passes(self) -> None:
        root = self.make_release()
        with patch.object(verify_release, "ROOT", root):
            verify_release.verify_policy_provenance()

    def test_modified_policy_is_rejected(self) -> None:
        root = self.make_release()
        (root / "profiles" / "GOUVERNANCE_PUBLICATION_v1.1.yaml").write_bytes(b"tampered")
        with patch.object(verify_release, "ROOT", root):
            with self.assertRaisesRegex(AssertionError, "Policy provenance mismatch"):
                verify_release.verify_policy_provenance()
