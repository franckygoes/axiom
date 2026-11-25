import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import verify_release


class ReleaseTests(unittest.TestCase):
    def fixture(self):
        holder = tempfile.TemporaryDirectory()
        self.addCleanup(holder.cleanup)
        root = Path(holder.name)
        (root / "x.txt").write_bytes(b"x")
        (root / "MANIFEST_SHA256.txt").write_text(
            "%s  ./x.txt\n" % hashlib.sha256(b"x").hexdigest(), encoding="utf-8"
        )
        return root

    def test_valid_manifest(self):
        root = self.fixture()
        with patch.object(verify_release, "ROOT", root):
            self.assertEqual(verify_release.verify_manifest(), 1)

    def test_modified_file_is_rejected(self):
        root = self.fixture()
        (root / "x.txt").write_text("changed", encoding="utf-8")
        with patch.object(verify_release, "ROOT", root), self.assertRaises(AssertionError):
            verify_release.verify_manifest()

    def test_unlisted_file_is_rejected(self):
        root = self.fixture()
        (root / "y.txt").write_text("y", encoding="utf-8")
        with patch.object(verify_release, "ROOT", root), self.assertRaises(AssertionError):
            verify_release.verify_manifest()

    def test_version_and_policy_are_explicit(self):
        self.assertEqual((verify_release.ROOT / "VERSION").read_text().strip(), "0.2.0")
        policy = json.loads((verify_release.ROOT / "policies/mission_registry_v0_2.json").read_text())
        self.assertEqual(policy["registry_version"], "0.2.0")
        self.assertFalse(policy["dynamic_profiles_allowed"])
        self.assertFalse(policy["external_actions_allowed"])


if __name__ == "__main__":
    unittest.main()
