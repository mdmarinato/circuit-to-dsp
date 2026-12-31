import json
from pathlib import Path
from unittest import TestCase
from scripts.check_source_catalog_package import REQUIRED,BASE_REQUIRED
ROOT=Path(__file__).resolve().parents[1]
class SourceCatalogPackageTests(TestCase):
    def test_exact_committed_archive_receipt_not_release(self):
        r=json.loads((ROOT/"database/source-revision-audits/source-catalog-package-396.json").read_text())
        self.assertEqual(r["packaged_commit"],"dc8bc946a3d4cd9056b8c00abc879b0824485173")
        self.assertEqual({v["format"] for v in r["rows"]},{"zip","tar"})
        a,b=r["rows"]
        self.assertEqual(a["required_sha256"],b["required_sha256"])
        self.assertEqual(set(a["required_sha256"]),set(BASE_REQUIRED))
        for v in (a,b):
            self.assertTrue(v["offline_regeneration_check"])
            self.assertEqual(v["case_count"],36);self.assertEqual(v["evidence_paths"],211)
        self.assertIn("no_release_or_deployment",r["scope"])

    def test_new_scoped_reference_destinations_in_both_archives(self):
        r=json.loads((ROOT/"database/source-revision-audits/source-catalog-package-398.json").read_text())
        self.assertEqual(r["packaged_commit"],"87f1f8db0690fe21fcd4991fcb3dd2059f3c7760")
        a,b=r["rows"]
        self.assertEqual(a["required_sha256"],b["required_sha256"])
        self.assertEqual(set(a["required_sha256"]),set(REQUIRED))
        self.assertTrue(a["offline_regeneration_check"] and b["offline_regeneration_check"])
