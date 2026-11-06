import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import verify_release


ROOT = Path(__file__).resolve().parents[1]


def sha(data):
    return hashlib.sha256(data).hexdigest()


class ManifestTests(unittest.TestCase):
    def fixture(self):
        holder = tempfile.TemporaryDirectory()
        self.addCleanup(holder.cleanup)
        root = Path(holder.name)
        (root / "x.txt").write_bytes(b"x")
        (root / "MANIFEST_SHA256.txt").write_text(
            "%s  ./x.txt\n" % sha(b"x"), encoding="utf-8"
        )
        return root

    def test_valid_manifest(self):
        root = self.fixture()
        with patch.object(verify_release, "ROOT", root):
            self.assertEqual(verify_release.verify_manifest(), 1)

    def test_modified_file_rejected(self):
        root = self.fixture()
        (root / "x.txt").write_text("y", encoding="utf-8")
        with patch.object(verify_release, "ROOT", root), self.assertRaises(AssertionError):
            verify_release.verify_manifest()

    def test_missing_file_rejected(self):
        root = self.fixture()
        (root / "x.txt").unlink()
        with patch.object(verify_release, "ROOT", root), self.assertRaises(AssertionError):
            verify_release.verify_manifest()

    def test_unlisted_file_rejected(self):
        root = self.fixture()
        (root / "y.txt").write_text("y", encoding="utf-8")
        with patch.object(verify_release, "ROOT", root), self.assertRaises(AssertionError):
            verify_release.verify_manifest()


class StructureTests(unittest.TestCase):
    def test_versions_are_explicit(self):
        self.assertEqual((ROOT / "VERSION").read_text(encoding="utf-8").strip(), "0.7.0-dev.1")
        self.assertEqual((ROOT / "components" / "governance_kernel" / "VERSION").read_text().strip(), "1.0.0")
        self.assertEqual((ROOT / "components" / "prompt_kernel" / "VERSION").read_text().strip(), "0.1.0")
        self.assertEqual((ROOT / "components" / "agent_core" / "VERSION").read_text().strip(), "0.1.0")
        self.assertEqual((ROOT / "components" / "ruche" / "VERSION").read_text().strip(), "0.1.0")
        self.assertEqual((ROOT / "components" / "prompty_planner" / "VERSION").read_text().strip(), "0.1.0")
        self.assertEqual((ROOT / "components" / "specialist_factory" / "VERSION").read_text().strip(), "0.1.0")
        self.assertEqual((ROOT / "components" / "elite_agent" / "VERSION").read_text().strip(), "0.1.0")
        self.assertEqual((ROOT / "components" / "mission_registry" / "VERSION").read_text().strip(), "0.1.0")
        self.assertEqual((ROOT / "components" / "run_journal" / "VERSION").read_text().strip(), "0.2.0")
        self.assertEqual((ROOT / "components" / "mission_control" / "VERSION").read_text().strip(), "0.1.0")

    def test_ruche_uses_shared_kernels(self):
        self.assertFalse((ROOT / "components" / "ruche" / "components").exists())
        source = (ROOT / "components" / "ruche" / "axiom_hive" / "bootstrap.py").read_text()
        self.assertIn("parents[3]", source)

    def test_lineage_is_structured_and_local_only(self):
        lineage = json.loads((ROOT / "lineage" / "SOURCE_LINEAGE.json").read_text(encoding="utf-8"))
        self.assertEqual(lineage["platform"], "AXIOM_PLATFORM_v0.7.0-dev.1")
        self.assertFalse(lineage["constraints"]["publication"])
        self.assertFalse(lineage["constraints"]["network"])
        self.assertFalse(lineage["constraints"]["source_deletion"])

    def test_historical_runtime_hashes_match(self):
        sources = json.loads((ROOT / "lineage" / "SOURCE_LINEAGE.json").read_text())["sources"]
        historical = [item for item in sources if item["id"].startswith("HISTORICAL_RUNTIME")]
        self.assertEqual(len(historical), 2)
        self.assertEqual(
            {item["tree_sha256_excluding_logs_manifest_caches"] for item in historical},
            {"b2b98175ba82be49e5581c89307c36c471b412bdde87b4614f12d0f13ce57a5f"},
        )


if __name__ == "__main__":
    unittest.main()
