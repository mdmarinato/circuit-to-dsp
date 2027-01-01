import json
from pathlib import Path
from unittest import TestCase
from scripts.check_source_catalog_package import REQUIRED,BASE_REQUIRED,SCOPED_398_REQUIRED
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
        self.assertEqual(set(a["required_sha256"]),set(SCOPED_398_REQUIRED))
        self.assertTrue(a["offline_regeneration_check"] and b["offline_regeneration_check"])

    def test_current_package_requires_all_ideal_blend_dependencies(self):
        for n in ("web/ideal-loaded-blend.html","web/ideal-loaded-blend.js","web/ideal-loaded-blend-kernel.js",
                  "web/ideal-loaded-blend-runtime.js","web/ideal-loaded-blend-csv.js","web/scoped-signal-csv.js",
                  "circuit2dsp/loaded_blend_profile.py","scripts/build_ideal_loaded_blend_kernel.py","web/ideal-loaded-blend-source.zip","scripts/build_ideal_loaded_blend_source.py","scripts/run_ideal_loaded_blend.py","scripts/check_loaded_blend_profile_runtime.py"):
            self.assertIn(n,REQUIRED)
            self.assertTrue((ROOT/n).is_file())

    def test_current_ideal_blend_exact_package_receipt(self):
        from hashlib import sha256
        raw=(ROOT/"database/source-revision-audits/ideal-loaded-blend-package-665.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"8674081d83b19799f901c910a65fb553093f0308c8f588161ad60a6ea3f378d3")
        r=json.loads(raw)
        self.assertEqual(r["packaged_commit"],"6af1fdf09511d54d61994ebb3629a1f8bd3a2087")
        self.assertEqual(r["packaged_tree"],"132ecbc5dad4d42c8fc3f38ac80bc1af58e3f856")
        self.assertEqual(r["regular_files_equal_across_zip_tar"],2689)
        self.assertTrue(r["two_independent_builds_byte_identical"])
        self.assertEqual(r["extracted_tar_node_tests_passed"],5)
        self.assertFalse(r["published_release_or_deployment"])
        for v in r["rows"]:
            self.assertEqual(v["case_count"],51)
            self.assertEqual(v["evidence_paths"],426)
            self.assertTrue(v["offline_regeneration_check"])

    def test_current_package_requires_balanced_reference_dependencies(self):
        from scripts.check_source_catalog_package import LOADED_BLEND_664_REQUIRED
        self.assertTrue(set(LOADED_BLEND_664_REQUIRED).issubset(REQUIRED))
        for n in ("web/ideal-balanced-coupling.html","web/ideal-balanced-coupling.js",
                  "web/ideal-balanced-coupling-kernels.js","web/ideal-balanced-coupling-runtime.js",
                  "web/ideal-balanced-coupling-csv.js","scripts/build_ideal_balanced_coupling_kernels.py",
                  "scripts/check_ideal_balanced_coupling_runtime.py","scripts/check_ideal_balanced_coupling_browser.cjs",
                  "web/ideal-balanced-coupling-source.zip","scripts/build_ideal_balanced_coupling_source.py",
                  "scripts/run_ideal_balanced_coupling.py"):
            self.assertIn(n,REQUIRED)
            self.assertTrue((ROOT/n).is_file())

    def test_balanced_exact_package_receipt(self):
        from hashlib import sha256
        raw=(ROOT/"database/source-revision-audits/ideal-balanced-coupling-package-688.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"c293025c37ff4b216847da7e359079d389175f68e5e22ff382d970e57e1079d6")
        r=json.loads(raw)
        self.assertEqual(r["packaged_commit"],"9c2ca5f7b6ed9753ef72a5dd75b3ce2bfa4e2c85")
        self.assertEqual(r["packaged_tree"],"dda3412cc3fb36eb459829c8cf7c93d42e6e2260")
        self.assertEqual(r["regular_files_equal_across_zip_tar"],2744)
        self.assertTrue(r["two_independent_builds_byte_identical"])
        self.assertEqual(r["extracted_targeted_python_tests_passed"],13)
        self.assertTrue(r["extracted_source_archive_verified"])
        self.assertFalse(r["published_release_or_deployment"])
        a,b=r["rows"]
        self.assertEqual(a["required_sha256"],b["required_sha256"])
        for row in r["rows"]:
            self.assertEqual(row["case_count"],52)
            self.assertEqual(row["evidence_paths"],437)
            self.assertEqual(len(row["required_sha256"]),33)
            self.assertTrue(row["offline_regeneration_check"])
