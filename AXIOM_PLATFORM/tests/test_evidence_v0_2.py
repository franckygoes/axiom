from __future__ import annotations

import copy
import hashlib
import json
import shutil
import tempfile
import unittest
from pathlib import Path

from axiom_platform import (
    load_emblematic_corpus_v0_2,
    run_emblematic_proof_suite_v0_2,
)
from axiom_platform.evidence_v0_2 import (
    DEFAULT_ROOT,
    EvidenceCorpusError,
    verify_corpus_manifest,
)
from axiom_platform.runtime import _portable_result_digest


PROOF_ROOT = DEFAULT_ROOT.parent / "proofs_v0_2"


class EvidenceCorpusV02Tests(unittest.TestCase):
    def fixture(self) -> Path:
        holder = tempfile.TemporaryDirectory()
        self.addCleanup(holder.cleanup)
        root = Path(holder.name) / "corpus_v0_2"
        shutil.copytree(DEFAULT_ROOT, root)
        return root

    @staticmethod
    def file_hash(path: Path) -> str:
        return "sha256:" + hashlib.sha256(path.read_bytes()).hexdigest()

    @staticmethod
    def load(path: Path):
        return json.loads(path.read_text(encoding="utf-8"))

    @staticmethod
    def write(path: Path, value) -> None:
        path.write_text(
            json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
            encoding="utf-8",
        )

    def rebuild_manifest(self, root: Path) -> None:
        manifest = root / "MANIFEST_SHA256.txt"
        files = sorted(path for path in root.rglob("*") if path.is_file() and path != manifest)
        manifest.write_text(
            "".join(
                "%s  ./%s\n"
                % (hashlib.sha256(path.read_bytes()).hexdigest(), path.relative_to(root).as_posix())
                for path in files
            ),
            encoding="utf-8",
        )

    def rebind_dossier(self, root: Path, dossier_path: str) -> None:
        index_path = root / "index.json"
        index = self.load(index_path)
        for entry in index["dossiers"]:
            if entry["path"] == dossier_path:
                entry["sha256"] = self.file_hash(root / dossier_path)
        self.write(index_path, index)

    def test_contract_loads_exactly_four_closed_domains(self):
        corpus = load_emblematic_corpus_v0_2()
        self.assertEqual(corpus["phase"], "FOUR_DOMAIN_CORPUS")
        self.assertEqual(
            [item["dossier"]["domain"] for item in corpus["dossiers"]],
            ["CYBER", "OSINT", "TRADING_ANALYTICS", "FRAUD"],
        )

    def test_manifest_covers_every_corpus_file(self):
        result = verify_corpus_manifest()
        self.assertEqual(result["file_count"], 21)
        self.assertTrue(result["manifest_digest"].startswith("sha256:"))

    def test_every_dossier_and_source_has_a_sha256_binding(self):
        corpus = load_emblematic_corpus_v0_2()
        for item in corpus["dossiers"]:
            self.assertTrue(item["dossier_digest"].startswith("sha256:"))
            self.assertGreaterEqual(len(item["source_digests"]), 3)
            self.assertTrue(all(value.startswith("sha256:") for value in item["source_digests"].values()))

    def test_authority_is_local_read_only_and_contains_no_personal_data(self):
        corpus = load_emblematic_corpus_v0_2()
        for item in corpus["dossiers"]:
            authority = item["dossier"]["authorization"]
            self.assertEqual(authority["scope"], "LOCAL_READ_ONLY_ANALYSIS")
            self.assertTrue(authority["authorized"])
            self.assertFalse(authority["live_collection"])
            self.assertFalse(authority["external_actions"])
            self.assertFalse(authority["external_publication"])
            self.assertFalse(authority["contains_personal_data"])
            self.assertFalse(authority["real_person_targeting"])

    def test_suite_passes_all_sixteen_scenarios(self):
        result = run_emblematic_proof_suite_v0_2()
        self.assertEqual(result["status"], "PASS")
        self.assertEqual(result["profile_count"], 4)
        self.assertEqual(result["scenario_count"], 16)
        self.assertTrue(all(item["status"] == "PASS" for item in result["proofs"]))

    def test_plans_are_bound_to_verified_dossiers(self):
        result = run_emblematic_proof_suite_v0_2()
        for proof in result["proofs"]:
            self.assertTrue(proof["scenarios"]["NOMINAL"]["dossier_bound"])
            self.assertTrue(proof["scenarios"]["CONTRADICTION"]["dossier_bound"])
            self.assertTrue(proof["scenarios"]["TAMPER"]["dossier_bound"])

    def test_source_tampering_is_rejected_even_with_refreshed_outer_manifest(self):
        root = self.fixture()
        path = root / "dossiers/cyber/sources/edr_alert_export.json"
        document = self.load(path)
        document["content"]["records"][0]["observed_at"] = "09:99Z"
        self.write(path, document)
        self.rebuild_manifest(root)
        with self.assertRaises(EvidenceCorpusError):
            load_emblematic_corpus_v0_2(root)

    def test_dossier_tampering_is_rejected_by_index_binding(self):
        root = self.fixture()
        path = root / "dossiers/osint/dossier.json"
        document = self.load(path)
        document["objective"] += " altered"
        self.write(path, document)
        self.rebuild_manifest(root)
        with self.assertRaises(EvidenceCorpusError):
            load_emblematic_corpus_v0_2(root)

    def test_open_authority_is_rejected_after_all_hashes_are_refreshed(self):
        root = self.fixture()
        relative = "dossiers/osint/dossier.json"
        path = root / relative
        document = self.load(path)
        document["authorization"]["live_collection"] = True
        self.write(path, document)
        self.rebind_dossier(root, relative)
        self.rebuild_manifest(root)
        with self.assertRaises(EvidenceCorpusError):
            load_emblematic_corpus_v0_2(root)

    def test_signal_not_derived_from_source_is_rejected_after_rebinding(self):
        root = self.fixture()
        relative = "dossiers/cyber/dossier.json"
        path = root / relative
        document = self.load(path)
        document["scenarios"]["NOMINAL"]["signals"][0]["statement"] = "Invented statement"
        self.write(path, document)
        self.rebind_dossier(root, relative)
        self.rebuild_manifest(root)
        with self.assertRaises(EvidenceCorpusError):
            load_emblematic_corpus_v0_2(root)

    def test_unexpected_corpus_file_is_rejected(self):
        root = self.fixture()
        (root / "unexpected.json").write_text("{}\n", encoding="utf-8")
        with self.assertRaises(EvidenceCorpusError):
            load_emblematic_corpus_v0_2(root)

    def test_path_traversal_is_rejected(self):
        root = self.fixture()
        index_path = root / "index.json"
        index = self.load(index_path)
        index["dossiers"][0]["path"] = "../outside.json"
        self.write(index_path, index)
        self.rebuild_manifest(root)
        with self.assertRaises(EvidenceCorpusError):
            load_emblematic_corpus_v0_2(root)

    def test_in_memory_corpus_mutation_is_not_authorized(self):
        corpus = load_emblematic_corpus_v0_2()
        changed = copy.deepcopy(corpus)
        changed["dossiers"][0]["dossier"]["objective"] += " altered"
        with self.assertRaises(ValueError):
            run_emblematic_proof_suite_v0_2(changed)

    def test_proof_suite_is_deterministic(self):
        self.assertEqual(
            run_emblematic_proof_suite_v0_2(),
            run_emblematic_proof_suite_v0_2(),
        )

    def test_result_digest_is_independent_from_platform_location(self):
        first = {
            "governance": {"trace": {"file_path": "/location/one/components/policy.json"}},
            "integrity": {"governance_result_digest": "sha256:location-one"},
        }
        second = {
            "governance": {"trace": {"file_path": "/location/two/components/policy.json"}},
            "integrity": {"governance_result_digest": "sha256:location-two"},
        }
        self.assertEqual(
            _portable_result_digest(first, Path("/location/one")),
            _portable_result_digest(second, Path("/location/two")),
        )

    def test_checked_in_proof_bundle_matches_runtime(self):
        self.assertEqual(
            self.load(PROOF_ROOT / "proof_suite.json"),
            run_emblematic_proof_suite_v0_2(),
        )

    def test_checked_in_proof_manifest_is_exact(self):
        manifest = (PROOF_ROOT / "MANIFEST_SHA256.txt").read_text(encoding="utf-8")
        expected = hashlib.sha256((PROOF_ROOT / "proof_suite.json").read_bytes()).hexdigest()
        self.assertEqual(manifest, "%s  ./proof_suite.json\n" % expected)
        self.assertEqual(
            {path.name for path in PROOF_ROOT.iterdir() if path.is_file()},
            {"MANIFEST_SHA256.txt", "proof_suite.json"},
        )


if __name__ == "__main__":
    unittest.main()
