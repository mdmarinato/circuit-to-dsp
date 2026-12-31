"""Strict v2 plan binds setup and calibration artifacts before the held-out capture."""
from copy import deepcopy
import json
from unittest import TestCase

from scripts.scoped_capture_models import MODELS
from scripts.scoped_capture_plan import load_plan
from test_scoped_capture_models import plan_doc


class ScopedCaptureFrozenPlanTests(TestCase):
    def test_version_two_distinct_exact_hashes_and_legacy_version_one(self):
        hashes = {"as_built_sha256": "a"*64, "calibration_sha256": "b"*64, "setup_sha256": "c"*64}
        for model in MODELS:
            doc = plan_doc(model)
            legacy = load_plan(json.dumps(doc).encode(), model)
            self.assertEqual(legacy.version, 1)
            self.assertIsNone(legacy.frozen_artifacts)
            doc.update(version=2, frozen_artifacts=hashes, frozen_utc="2026-01-02T00:00:00Z")
            result = load_plan(json.dumps(doc).encode(), model)
            self.assertEqual(result.version, 2)
            self.assertEqual(result.frozen_artifacts, hashes)
            self.assertEqual(result.frozen_utc, doc["frozen_utc"])
            for changes in ({"version": 1}, {"version": 3}, {"frozen_artifacts": {"as_built_sha256": "a"*64}},
                            {"frozen_artifacts": dict.fromkeys(hashes, "d"*64)},
                            {"frozen_artifacts": {**hashes, "setup_sha256": "z"*64}}):
                bad = deepcopy(doc); bad.update(changes)
                with self.subTest(changes=changes), self.assertRaises(ValueError):
                    load_plan(json.dumps(bad).encode(), model)
