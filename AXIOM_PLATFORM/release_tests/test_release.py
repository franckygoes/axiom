import hashlib
import json
import subprocess
import sys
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
    def test_candidate_human_decision_is_bounded(self):
        decision = json.loads(
            (ROOT / "release" / "CANDIDATE_DECISION_J0_2026-11-24.json").read_text(
                encoding="utf-8"
            )
        )
        self.assertEqual(decision["authority"], "APICULTEUR")
        self.assertEqual(decision["decisions"]["strictly_local_usage"], "GO")
        self.assertEqual(decision["decisions"]["private_release_adoption"], "REVIEW")
        self.assertEqual(decision["decisions"]["publication"], "BLOCK")
        self.assertEqual(decision["decisions"]["real_billing"], "BLOCK")
        self.assertEqual(decision["decisions"]["external_action"], "BLOCK")
        self.assertFalse(decision["release_approved"])
        self.assertFalse(decision["publication_authorized"])
        self.assertFalse(decision["external_actions_authorized"])

    def test_versions_are_explicit(self):
        self.assertEqual((ROOT / "VERSION").read_text(encoding="utf-8").strip(), "1.2.0-dev.3")
        self.assertEqual((ROOT / "components" / "governance_kernel" / "VERSION").read_text().strip(), "1.0.0")
        self.assertEqual((ROOT / "components" / "prompt_kernel" / "VERSION").read_text().strip(), "0.1.0")
        self.assertEqual((ROOT / "components" / "agent_core" / "VERSION").read_text().strip(), "0.1.0")
        self.assertEqual((ROOT / "components" / "ruche" / "VERSION").read_text().strip(), "0.2.0")
        self.assertEqual((ROOT / "components" / "prompty_planner" / "VERSION").read_text().strip(), "0.2.0")
        self.assertEqual((ROOT / "components" / "specialist_factory" / "VERSION").read_text().strip(), "0.1.0")
        self.assertEqual((ROOT / "components" / "elite_agent" / "VERSION").read_text().strip(), "0.1.0")
        self.assertEqual((ROOT / "components" / "mission_registry" / "VERSION").read_text().strip(), "0.2.0")
        self.assertEqual((ROOT / "components" / "run_journal" / "VERSION").read_text().strip(), "0.4.0")
        self.assertEqual((ROOT / "components" / "mission_control" / "VERSION").read_text().strip(), "0.3.0")
        self.assertEqual((ROOT / "components" / "openai_boundary" / "VERSION").read_text().strip(), "0.1.0")

    def test_ruche_uses_shared_kernels(self):
        self.assertFalse((ROOT / "components" / "ruche" / "components").exists())
        source = (ROOT / "components" / "ruche" / "axiom_hive" / "bootstrap.py").read_text()
        self.assertIn("parents[3]", source)

    def test_lineage_is_structured_and_local_only(self):
        lineage = json.loads((ROOT / "lineage" / "SOURCE_LINEAGE.json").read_text(encoding="utf-8"))
        self.assertEqual(lineage["platform"], "AXIOM_PLATFORM_v1.2.0-dev.3")
        versions = {item["id"]: item.get("version") for item in lineage["sources"]}
        self.assertEqual(versions["RUN_JOURNAL"], "0.4.0")
        self.assertEqual(versions["MISSION_CONTROL"], "0.3.0")
        self.assertEqual(versions["OPENAI_BOUNDARY"], "0.1.0")
        self.assertEqual(versions["AVASO_BILLING"], "0.1.0")
        unhashed = {
            "PROMPTY_PLANNER", "AXIOM_ELITE_AGENT", "MISSION_REGISTRY", "RUN_JOURNAL",
            "MISSION_CONTROL", "SPECIALIST_FACTORY", "OPENAI_BOUNDARY", "AVASO_BILLING",
        }
        for identifier in unhashed:
            component = {
                "PROMPTY_PLANNER": "prompty_planner", "AXIOM_ELITE_AGENT": "elite_agent",
                "MISSION_REGISTRY": "mission_registry", "RUN_JOURNAL": "run_journal",
                "MISSION_CONTROL": "mission_control", "SPECIALIST_FACTORY": "specialist_factory",
                "OPENAI_BOUNDARY": "openai_boundary", "AVASO_BILLING": "avaso_billing",
            }[identifier]
            self.assertEqual(
                versions[identifier],
                (ROOT / "components" / component / "VERSION").read_text(encoding="utf-8").strip(),
                identifier,
            )
        self.assertEqual(lineage["hash_snapshot_date"], "2026-11-07")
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

    def test_v1_acceptance_contract_is_explicit(self):
        acceptance = json.loads((ROOT / "release" / "ACCEPTANCE_V1.json").read_text(encoding="utf-8"))
        self.assertEqual(acceptance["schema_version"], "1.1")
        self.assertEqual(acceptance["release"], "AXIOM_PLATFORM_v1.1.0")
        self.assertEqual(acceptance["verification"]["expected_tests"], 406)
        self.assertEqual(acceptance["verification"]["platform_manifest_files"], 320)
        self.assertEqual(acceptance["verification"]["evidence_dossiers"], 4)
        self.assertEqual(acceptance["verification"]["evidence_source_files"], 14)
        self.assertEqual(acceptance["verification"]["emblematic_scenarios"], 16)
        self.assertEqual(acceptance["verification"]["resilience_scenarios"], 10)
        self.assertEqual(acceptance["verification"]["claim_evidence_entries"], 20)
        self.assertEqual(acceptance["verification"]["mission_control_version"], "0.2.0")
        self.assertEqual(acceptance["verification"]["run_journal_version"], "0.3.0")
        self.assertTrue(acceptance["verification"]["private_ci_required"])
        self.assertEqual(acceptance["python_matrix"], ["3.10", "3.11", "3.12", "3.13", "3.14"])
        self.assertFalse(acceptance["publication_authorized"])
        self.assertFalse(acceptance["license_decided"])
        self.assertTrue(
            {
                "EXACT_RECOVERY_BINDING",
                "NO_COMPLETED_STAGE_REEXECUTION",
                "VERIFIED_KEY_FREE_PROOF_EXPORT",
            }.issubset(set(acceptance["security_invariants"]))
        )
        for relative_path in acceptance["evidence"]:
            self.assertTrue((ROOT / relative_path).is_file(), relative_path)

    def test_v1_documentation_set_is_complete(self):
        required = {
            "CLAIM_EVIDENCE_MATRIX_V1_1.md",
            "INSTALLATION.md", "OPERATING_GUIDE.md", "RELEASE_ACCEPTANCE.md",
            "SECURITY_MODEL.md", "WHITE_PAPER.md",
        }
        self.assertTrue(required.issubset({path.name for path in (ROOT / "docs").iterdir()}))
        security = (ROOT / "docs" / "SECURITY_MODEL.md").read_text(encoding="utf-8")
        self.assertIn("127.0.0.1", security)
        self.assertIn("HMAC-SHA-256", security)
        self.assertIn("hors périmètre", security)

    def test_v1_1_claim_evidence_matrix_is_bounded(self):
        matrix = (ROOT / "docs" / "CLAIM_EVIDENCE_MATRIX_V1_1.md").read_text(encoding="utf-8")
        self.assertEqual(sum("| AX-%02d |" % index in matrix for index in range(1, 21)), 20)
        self.assertIn("artefact exécutable ou manifesté", matrix)
        self.assertIn("Limite explicite", matrix)
        self.assertIn("406 tests", matrix)
        self.assertNotIn("/Users/", matrix)

    def test_distributed_metadata_has_no_owner_absolute_path(self):
        targets = list((ROOT / "docs").glob("*.md")) + [ROOT / "lineage" / "SOURCE_LINEAGE.json"]
        for target in targets:
            content = target.read_text(encoding="utf-8")
            self.assertNotIn("/Users/", content, target.name)
            self.assertNotIn("C:\\Users\\", content, target.name)

    def test_portable_mission_control_launcher(self):
        result = subprocess.run(
            [sys.executable, str(ROOT / "mission_control.py"), "--help"],
            cwd=ROOT,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("--storage", result.stdout)
        self.assertIn("--key-file", result.stdout)

    def test_publication_and_license_remain_closed(self):
        status = (ROOT / "LICENSE_STATUS.md").read_text(encoding="utf-8")
        self.assertIn("Aucune licence publique", status)
        self.assertIn("ne doit pas devenir public", status)
        self.assertFalse((ROOT.parent / "LICENSE").exists())


if __name__ == "__main__":
    unittest.main()
