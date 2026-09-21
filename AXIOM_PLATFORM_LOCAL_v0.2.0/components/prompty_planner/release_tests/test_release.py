from __future__ import annotations

import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import verify_release


def sha(value):
    return hashlib.sha256(value).hexdigest()


class ManifestTests(unittest.TestCase):
    def fixture(self):
        holder = tempfile.TemporaryDirectory()
        self.addCleanup(holder.cleanup)
        root = Path(holder.name)
        (root / "x.txt").write_bytes(b"x")
        (root / "MANIFEST_SHA256.txt").write_text("%s  ./x.txt\n" % sha(b"x"), encoding="utf-8")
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


class AssetTests(unittest.TestCase):
    def test_version_is_explicit(self):
        self.assertEqual((verify_release.ROOT / "VERSION").read_text().strip(), "0.1.0")

    def test_policy_is_closed(self):
        policy = json.loads((verify_release.ROOT / "policies/planner_policy_v0_1.json").read_text())
        self.assertFalse(policy["dynamic_topology_allowed"])
        self.assertFalse(policy["unregistered_agents_allowed"])
        self.assertFalse(policy["external_actions_allowed"])

    def test_blueprint_has_one_bounded_action(self):
        blueprint = json.loads((verify_release.ROOT / "blueprints/prompty_planner.json").read_text())
        self.assertEqual(blueprint["actions_whitelist"], ["BUILD_HIVE_PLAN"])
        self.assertEqual(blueprint["execution_policy"]["max_cycles"], 1)


if __name__ == "__main__":
    unittest.main()
