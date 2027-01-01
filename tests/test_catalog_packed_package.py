"""Exact local CP721 archive receipt, not a published release."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_source_catalog_package import ROOT, REQUIRED


class CatalogPackedPackageTest(TestCase):
    def test_actual_package_receipt(self):
        raw=(ROOT/"database/source-revision-audits/catalog-packed-package-722.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),
                         "ddad1651eb9a7d0782d4db5ded2b6a6fa6ddf2d1a291653cda6316ef5c88f0d0")
        r=json.loads(raw)
        self.assertEqual(r["packaged_commit"],"3f4ebc1f07aba4c4f6a1d3bb93c6a0ae22bd4023")
        self.assertEqual(r["packaged_tree"],"eb4bbe084f904a70e46e593e16ff3f51eb40bf1c")
        self.assertEqual(r["regular_files_equal_across_zip_tar"],2831)
        self.assertTrue(r["two_independent_builds_byte_identical"])
        self.assertTrue(r["mutated_zip_packed_receipt_refused"])
        self.assertFalse(r["published_release_or_deployment"])
        self.assertEqual(r["rows"][0]["required_sha256"],r["rows"][1]["required_sha256"])
        for row in r["rows"]:
            self.assertEqual(set(row["required_sha256"]),set(REQUIRED))
            self.assertEqual((row["case_count"],row["evidence_paths"]),(55,465))
            self.assertTrue(row["offline_regeneration_check"])
        for path,digest in r["packed_evidence_sha256"].items():
            self.assertEqual(sha256((ROOT/path).read_bytes()).hexdigest(),digest)
