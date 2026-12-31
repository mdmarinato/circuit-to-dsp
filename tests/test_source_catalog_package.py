import json
from pathlib import Path
from unittest import TestCase
from scripts.check_source_catalog_package import REQUIRED
ROOT=Path(__file__).resolve().parents[1]
class SourceCatalogPackageTests(TestCase):
    def test_exact_committed_archive_receipt_not_release(self):
        r=json.loads((ROOT/"database/source-revision-audits/source-catalog-package-396.json").read_text())
        self.assertEqual(r["packaged_commit"],"dc8bc946a3d4cd9056b8c00abc879b0824485173")
        self.assertEqual({v["format"] for v in r["rows"]},{"zip","tar"})
        a,b=r["rows"]
        self.assertEqual(a["required_sha256"],b["required_sha256"])
        self.assertEqual(set(a["required_sha256"]),set(REQUIRED))
        for v in (a,b):
            self.assertTrue(v["offline_regeneration_check"])
            self.assertEqual(v["case_count"],36);self.assertEqual(v["evidence_paths"],211)
        self.assertIn("no_release_or_deployment",r["scope"])
