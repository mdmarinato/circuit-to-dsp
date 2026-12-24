"""Keep provenance and outcomes separate for pinned external circuits."""
from collections import Counter
import hashlib
import json
from pathlib import Path
from unittest import TestCase

ROOT = Path(__file__).resolve().parents[1] / "external-holdout-meta"


class ExternalHoldoutManifestTest(TestCase):
    def test_effect_rows_match_the_frozen_cases_without_double_counting_mounts(self):
        frozen = (ROOT / "fx-freeze.json").read_bytes()
        observations = json.loads((ROOT / "fx-observed.json").read_bytes())
        spec = json.loads(frozen)
        self.assertEqual(hashlib.sha256(frozen).hexdigest(), observations["frozen_manifest_sha256"])
        self.assertEqual(spec["preview_head"], observations["preview_head"])
        supported = {item["id"]: item for item in spec["cases"]}
        self.assertEqual(len(supported), 3)
        self.assertEqual(len({item["source_sha256"] for item in supported.values()}), 3)
        self.assertEqual(Counter(row["id"] for row in observations["rows"]),
                         Counter(dict.fromkeys(supported, 2)))
        for case, item in supported.items():
            matches = [row for row in observations["rows"] if row["id"] == case]
            self.assertEqual({row["mount"] for row in matches}, {"/", "/circuit2vult"})
            self.assertEqual(len({row["compiled_js_sha256"] for row in matches}), 1)
            for row in matches:
                self.assertEqual(row["graph_status"], item["expect"]["graph_status"])
                self.assertEqual(row["convert_status"], item["expect"]["convert_status"])
                self.assertTrue(row["pin_value_match"])
                self.assertEqual(row["frequency_spots"], len(item["expect"]["analytical_response"]))
                self.assertLessEqual(row["max_gain_error_db"], spec["oracle"]["gain_tolerance_db"])
                self.assertLessEqual(row["max_phase_error_deg"], spec["oracle"]["phase_tolerance_deg"])

    def test_negative_coverage_keeps_topology_only_distinct_from_export(self):
        frozen = (ROOT / "negative-nominations.json").read_bytes()
        spec = json.loads(frozen)
        observed = json.loads((ROOT / "negative-observed.json").read_bytes())
        self.assertEqual(hashlib.sha256(frozen).hexdigest(), observed["frozen_manifest_sha256"])
        expected = {r["id"]: r["source_sha256"] for r in spec["negative_cases"]}
        self.assertEqual(len(expected), 10)
        self.assertEqual(len(observed["rows"]), 20)
        self.assertEqual({r["id"] for r in observed["rows"]}, set(expected))
        self.assertEqual({(r["id"], r["mount"]) for r in observed["rows"]},
                         {(case, mount) for case in expected for mount in ("/", "/circuit2vult")})
        for row in observed["rows"]:
            self.assertEqual(row["pinned_original_sha256"], expected[row["id"]])
            self.assertEqual(row["outcome"], "blocked")
            self.assertFalse(row["graph"]["artifact_fields_present"])
            self.assertEqual(row["direct_convert"]["http"], 422)
            self.assertEqual(row["direct_convert"]["mime"], "text/plain")
            self.assertFalse(row["direct_convert"].get("artifact_fields_present", []))
        self.assertEqual(sum(r["graph"]["http"] == 200 for r in observed["rows"]), 12)
