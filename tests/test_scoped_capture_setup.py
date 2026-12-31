"""Synthetic schema-only frozen setup controls; not operator measurements."""
from copy import deepcopy
import json
from unittest import TestCase

from scripts.scoped_capture_models import MODELS
from scripts.scoped_capture_native import digest
from scripts.scoped_capture_plan import load_plan
from scripts.scoped_capture_setup import bind_setup
from test_scoped_capture_models import plan_doc


def setup_fixture(model, *, freeze="2026-01-02T12:00:00Z"):
    doc = plan_doc(model)
    built = "a"*64
    cal = "b"*64
    setup = {
        "version": 1, "kind": f"scoped_{model.slug}_setup_declaration",
        "recorded_utc": "2026-01-02T00:00:00Z",
        "model_sha256": doc["model_sha256"], "as_built_revision": "fixture-only",
        "unit_id": "fixture-only", "as_built_sha256": built, "conditions": "inert fixture",
        "stimulus": "inert", "load": "inert", "controls": "inert", "routing": "inert",
        "measurement_points": {k:f"test label {i}" for i,k in enumerate(model.input_channels + model.output_channels)},
        "actual_source_load_basis": "schema-only fixture", "model_boundary_deviations": "schema-only fixture",
    }
    raw = json.dumps(setup).encode()
    doc.update(version=2, frozen_utc=freeze, frozen_artifacts={
        "as_built_sha256": built, "calibration_sha256": cal, "setup_sha256": digest(raw)})
    receipt = {
        "predeclared_limits": {"frozen_utc": freeze},
        "as_built": {"revision": "fixture-only", "unit_id": "fixture-only", "record": {"sha256": built}},
        "calibration": {"performed_utc": "2026-01-01T00:00:00Z", "record": {"sha256": cal}},
        "protocol": {k: setup[k] for k in ("stimulus", "load", "controls", "routing")},
    }
    receipt["protocol"]["procedure"] = {"sha256": digest(raw)}
    pair = {"conditions": "inert fixture", "captured_utc": "2026-01-03T00:00:00Z"}
    return doc, setup, receipt, pair


class ScopedCaptureSetupTests(TestCase):
    def test_exact_all_models_metadata_only(self):
        for model in MODELS:
            doc, setup, receipt, pair = setup_fixture(model)
            plan = load_plan(json.dumps(doc).encode(), model)
            result = bind_setup(json.dumps(setup).encode(), plan, receipt, pair)
            self.assertTrue(result["setup_metadata_bound"])
            self.assertFalse(result["setup_verified"])
            self.assertEqual(result["setup_sha256"], doc["frozen_artifacts"]["setup_sha256"])

    def test_changed_frozen_hash_conditions_and_time_refused(self):
        model = MODELS[1]
        doc, setup, receipt, pair = setup_fixture(model)
        plan = load_plan(json.dumps(doc).encode(), model)
        raw = json.dumps(setup).encode()
        cases = (
            ({**receipt, "calibration": {**receipt["calibration"], "record":{"sha256":"c"*64}}}, pair),
            ({**receipt, "predeclared_limits": {"frozen_utc": "2026-01-02T13:00:00Z"}}, pair),
            ({**receipt, "calibration": {**receipt["calibration"], "performed_utc":"2026-01-03T00:00:00Z"}}, pair),
            (receipt, {**pair, "conditions": "different"}),
        )
        for r,p in cases:
            with self.assertRaises(ValueError):
                bind_setup(raw, plan, r, p)
        # Even a self-consistently rehashed but incomplete declaration refuses.
        changed = deepcopy(setup)
        del changed["measurement_points"][model.output_channels[0]]
        raw_bad = json.dumps(changed).encode()
        doc["frozen_artifacts"]["setup_sha256"] = digest(raw_bad)
        receipt["protocol"]["procedure"]["sha256"] = digest(raw_bad)
        with self.assertRaisesRegex(ValueError, "measurement points"):
            bind_setup(raw_bad, load_plan(json.dumps(doc).encode(), model), receipt, pair)
