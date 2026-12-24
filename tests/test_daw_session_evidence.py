"""Use numerical dummy files only; no DAW or artifact certification."""
import hashlib
import json
from pathlib import Path
import tempfile
import unittest

from scripts.check_daw_session_evidence import check_receipt


class DawSessionEvidenceTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.receipt = self.root / "receipt.json"
        cases = ("scan", "render_reference", "repeat_reset", "save_reopen",
                 "rate_boundary", "mono_routing", "bypass")
        self.data = {
            "version": 1, "kind": "daw_session", "git_head": "1" * 40, "git_tree": "2" * 40,
            "profile": "fixed_effect", "format": "clap",
            "host": {"name": "synthetic fixture", "version": "0", "os": "test", "architecture": "test"},
            "package": self.write("dummy-package.txt", b"1.0 0.0"),
            "cases": {case: {"result": "passed",
                             "evidence": [self.write(f"{case}.txt", b"0.0 -1.0 0.0")]}
                      for case in cases},
        }

    def write(self, name, body):
        (self.root / name).write_bytes(body)
        return {"path": name, "sha256": hashlib.sha256(body).hexdigest()}

    def run_check(self):
        self.receipt.write_text(json.dumps(self.data))
        return check_receipt(self.receipt)

    def test_shape_and_hashes_are_not_certification(self):
        self.assertEqual(self.run_check()["scope"], "receipt shape and file hashes only")

    def test_scanner_or_harness_is_not_a_session(self):
        for kind in ("scanner", "test_host"):
            with self.subTest(kind=kind):
                self.data["kind"] = kind
                with self.assertRaisesRegex(ValueError, "not a harness or scanner"):
                    self.run_check()

    def test_missing_profile_case_is_rejected(self):
        self.data["profile"] = "controlled_effect"
        with self.assertRaisesRegex(ValueError, "case"):
            self.run_check()

    def test_failed_case_is_rejected(self):
        self.data["cases"]["save_reopen"]["result"] = "failed"
        with self.assertRaisesRegex(ValueError, "Case not accepted"):
            self.run_check()

    def test_changed_file_is_rejected(self):
        (self.root / "scan.txt").write_bytes(b"5")
        with self.assertRaisesRegex(ValueError, "SHA-256 differs"):
            self.run_check()

    def test_relative_traversal_is_rejected(self):
        self.data["package"]["path"] = "../dummy-package.txt"
        with self.assertRaisesRegex(ValueError, "clean relative"):
            self.run_check()

    def test_symlink_is_rejected(self):
        (self.root / "link.txt").symlink_to("scan.txt")
        self.data["cases"]["scan"]["evidence"][0]["path"] = "link.txt"
        with self.assertRaisesRegex(ValueError, "No symlinks"):
            self.run_check()

    def test_artifact_cannot_substitute_for_session_record(self):
        self.data["cases"]["scan"]["evidence"] = [self.data["package"]]
        with self.assertRaisesRegex(ValueError, "Package alone"):
            self.run_check()

    def test_duplicate_receipt_field_is_rejected(self):
        self.receipt.write_text('{"kind":"scanner","kind":"daw_session"}')
        with self.assertRaisesRegex(ValueError, "Duplicate key"):
            check_receipt(self.receipt)
