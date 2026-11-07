from __future__ import annotations

import hashlib
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import verify_release
from axiom_mission_control.server import MAX_REQUEST_BYTES


ROOT = Path(__file__).resolve().parents[1]


class ReleaseTests(unittest.TestCase):
    def test_version_is_explicit(self):
        self.assertEqual((ROOT / "VERSION").read_text(encoding="utf-8").strip(), "0.2.0")

    def test_request_budget_is_bounded(self):
        self.assertEqual(MAX_REQUEST_BYTES, 1024 * 1024)

    def test_static_assets_are_local(self):
        for name in ("index.html", "app.css", "app.js"):
            self.assertTrue((ROOT / "static" / name).is_file())
        source = (ROOT / "static" / "index.html").read_text(encoding="utf-8")
        self.assertNotIn("https://", source)
        self.assertNotIn("http://", source)
        script = (ROOT / "static" / "app.js").read_text(encoding="utf-8")
        self.assertNotIn("https://", script)
        self.assertNotIn("http://", script)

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
