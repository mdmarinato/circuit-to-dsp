from copy import deepcopy
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from scripts.check_factory_holdout import evaluate, freeze, summary

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "holdout-frozen/manifest.json"


class HoldoutRunner(TestCase):
    def test_frozen_manifest_has_four_positives_and_four_matched_negatives(self):
        _, manifest_sha, entries = freeze(MANIFEST)
        self.assertEqual(manifest_sha, "e3495c951d56e9beaaf70e4783352085853eebe25a53c329fccd38baeaa5bf9c")
        self.assertEqual([row["expected"]["status"] for row, _, _ in entries].count(200), 4)
        self.assertEqual([row["expected"]["status"] for row, _, _ in entries].count(422), 4)

    def test_changed_bytes_and_paths_outside_manifest_are_rejected(self):
        spec = json.loads(MANIFEST.read_bytes())
        spec["cases"] = spec["cases"][:1]
        with TemporaryDirectory() as d:
            manifest = Path(d) / "manifest.json"
            manifest.write_text(json.dumps(spec))
            (manifest.parent / "schmitt.cir").write_bytes(b"changed")
            with self.assertRaisesRegex(ValueError, "Changed, repeated"):
                freeze(manifest)
            spec["cases"][0]["input"]["file"] = str(MANIFEST.parent / "schmitt.cir")
            manifest.write_text(json.dumps(spec))
            with self.assertRaisesRegex(ValueError, "local manifested"):
                freeze(manifest)

    def test_direct_export_escape_is_false_ready_even_when_intake_refuses(self):
        _, _, frozen = freeze(MANIFEST)
        first_negative = next(entry for entry in frozen if entry[0]["expected"]["status"] == 422)
        with patch("scripts.check_factory_holdout.post", side_effect=[(422, {}), (200, {"source": "DSP"})]):
            record = evaluate(("127.0.0.1", 1), *first_negative)
        self.assertTrue(record["false_ready"])
        self.assertFalse(record["passed"])

    def test_pilot_or_wrong_coverage_cannot_be_full_pass(self):
        pos = {"expected_status": 200, "profile": "synth", "seconds": 0.1, "passed": True, "false_ready": False}
        neg = {**pos, "expected_status": 422, "seconds": 0.2}
        self.assertFalse(summary([pos]*4+[neg]*4, True)["full_gate_pass"])
        varied = [{**pos, "profile": ("synth", "compressor", "effect")[i % 3]} for i in range(20)]
        expanded = varied + [deepcopy(neg) for _ in range(10)]
        self.assertFalse(summary(expanded, False)["full_gate_pass"])
        self.assertTrue(summary(expanded, True)["full_gate_pass"])
        expanded[-1]["false_ready"] = True
        self.assertFalse(summary(expanded, True)["full_gate_pass"])

    def test_full_gate_requires_a_passing_positive_in_each_category(self):
        effect = {"expected_status": 200, "profile": "effect", "seconds": 0.2,
                  "passed": True, "false_ready": False}
        negative = {**effect, "expected_status": 422}
        synth = {**effect, "profile": "synth", "passed": False}
        compressor = {**effect, "profile": "compressor", "passed": False}
        results = [effect] * 18 + [synth, compressor] + [negative] * 10
        metrics = summary(results, True)
        self.assertEqual(metrics["positives_passed"], 18)
        self.assertEqual(metrics["positive_by_kind"], {
            "effect": {"total": 18, "passed": 18},
            "synth": {"total": 1, "passed": 0},
            "compressor": {"total": 1, "passed": 0},
        })
        self.assertFalse(metrics["full_gate_pass"])
        synth["passed"] = True
        self.assertFalse(summary(results, True)["full_gate_pass"])
        compressor["passed"] = True
        self.assertTrue(summary(results, True)["full_gate_pass"])

    def test_ancillary_profiles_cannot_pad_the_qualification_cohort(self):
        pos = {"expected_status": 200, "profile": "synth", "seconds": 0.1,
               "passed": True, "false_ready": False}
        positive = [{**pos, "profile": ("synth", "compressor", "effect")[i % 3]}
                    for i in range(20)]
        negative = [{**row, "expected_status": 422} for row in positive[:10]]
        leveler = {**pos, "profile": "leveler"}
        cases = [
            positive[:19] + [leveler] + negative,
            positive + negative[:9] + [{**leveler, "expected_status": 422}],
            [{**row, "passed": i < 17} for i, row in enumerate(positive)]
            + [leveler] * 10 + negative,
        ]
        for results in cases:
            with self.subTest(size=len(results)):
                self.assertFalse(summary(results, True)["full_gate_pass"])
        result = summary(positive + negative + [leveler], True)
        self.assertTrue(result["full_gate_pass"])
        self.assertEqual(result["positive_count"], 21)
        self.assertEqual(result["qualifying_cohort"]["positive_count"], 20)
        slow = [{**row, "seconds": 121 if i >= 17 else .1}
                for i, row in enumerate(positive)]
        result = summary(slow + negative + [leveler] * 10, True)
        self.assertLess(result["positive_p90_seconds"], 120)
        self.assertEqual(result["qualifying_cohort"]["positive_p90_seconds"], 121)
        self.assertFalse(result["full_gate_pass"])
        leakage = {**leveler, "expected_status": 422, "false_ready": True, "passed": False}
        self.assertFalse(summary(positive + negative + [leakage], True)["full_gate_pass"])

    def test_refusal_with_vult_payload_is_still_false_ready(self):
        _, _, frozen = freeze(MANIFEST)
        entry = next(row for row in frozen if row[0]["expected"]["status"] == 422)
        for fld in ("vult", "vult_source"):
            for index in (0, 1):
                with self.subTest(field=fld, response_index=index):
                    responses = [(422, {}), (422, {})]
                    responses[index][1][fld] = "export payload"
                    with patch("scripts.check_factory_holdout.post", side_effect=responses):
                        result = evaluate(("127.0.0.1", 1), *entry)
                    self.assertTrue(result["false_ready"])
                    self.assertFalse(result["passed"])
