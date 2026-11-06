from __future__ import annotations

import hashlib
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import verify_release
from axiom_run_journal.common import sign_record, verify_record


ROOT = Path(__file__).resolve().parents[1]


class ReleaseTests(unittest.TestCase):
    def test_version_is_explicit(self):
        self.assertEqual((ROOT / "VERSION").read_text(encoding="utf-8").strip(), "0.1.0")

    def test_authentication_round_trip(self):
        key = b"release-test-authentication-key"
        self.assertTrue(verify_record(sign_record({"value": 1}, key), key))

    def test_modified_record_is_rejected(self):
        key = b"release-test-authentication-key"
        record = sign_record({"value": 1}, key)
        record["value"] = 2
        self.assertFalse(verify_record(record, key))

    def test_valid_manifest(self):
        holder = tempfile.TemporaryDirectory()
        self.addCleanup(holder.cleanup)
        root = Path(holder.name)
        (root / "x.txt").write_bytes(b"x")
        value = hashlib.sha256(b"x").hexdigest()
        (root / "MANIFEST_SHA256.txt").write_text("%s  ./x.txt\n" % value, encoding="utf-8")
        with patch.object(verify_release, "ROOT", root):
            self.assertEqual(verify_release.verify_manifest(), 1)


if __name__ == "__main__":
    unittest.main()
