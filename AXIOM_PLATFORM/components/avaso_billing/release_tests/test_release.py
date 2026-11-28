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
        (root / "extra.txt").write_text("extra", encoding="utf-8")
        with patch.object(verify_release, "ROOT", root), self.assertRaises(AssertionError):
            verify_release.verify_manifest()

    def test_version_and_policies_are_closed(self):
        self.assertEqual((verify_release.ROOT / "VERSION").read_text().strip(), "0.1.0")
        planner = json.loads((verify_release.ROOT / "policies/planner_policy_v0_1.json").read_text())
        hive = json.loads((verify_release.ROOT / "policies/hive_policy_v0_1.json").read_text())
        self.assertFalse(planner["external_actions_allowed"])
        self.assertFalse(planner["dynamic_topology_allowed"])
        self.assertFalse(hive["external_routes_allowed"])
        self.assertEqual(hive["mission_profiles"], ["AVASO_BILLING_V0_1"])

    def test_non_production_status_is_declared(self):
        readme = (verify_release.ROOT / "README.md").read_text(encoding="utf-8")
        self.assertIn("Statut : `NON_PRODUCTION / NO_LIVE_BILLING`", readme)


if __name__ == "__main__":
    unittest.main()
