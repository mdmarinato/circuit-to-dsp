"""V2 end-to-end with only inert synthetic test artifacts, never actual physical evidence."""
import json
from unittest import TestCase
from unittest.mock import patch

import test_compare_scoped_capture_models
from test_scoped_capture_setup import setup_fixture
from scripts.scoped_capture_models import ADDER
from scripts.compare_scoped_physical_capture import compare


class ScopedCaptureFrozenComparisonTests(TestCase):
    def fixture(self):
        # Reuse the inert test-only captured zero sample documents and actual native runner.
        f, data, pair, put = test_compare_scoped_capture_models.ScopedCaptureModelDispatchTests.fixture(self, ADDER)
        doc, setup, _, _ = setup_fixture(ADDER)
        setup.update(as_built_revision=data["as_built"]["revision"],
                     unit_id=data["as_built"]["unit_id"],
                     as_built_sha256=data["as_built"]["record"]["sha256"],
                     conditions=pair["conditions"])
        for key in ("stimulus", "load", "controls", "routing"):
            setup[key] = data["protocol"][key]
        put(data["protocol"]["procedure"], json.dumps(setup).encode())
        doc["frozen_artifacts"] = {
            "as_built_sha256": data["as_built"]["record"]["sha256"],
            "setup_sha256": data["protocol"]["procedure"]["sha256"],
            "calibration_sha256": data["calibration"]["record"]["sha256"],
        }
        put(data["predeclared_limits"]["record"], json.dumps(doc).encode())
        f.write(data)
        return f, data, pair, put, doc, setup

    def test_actual_runner_strict_frozen_v2(self):
        f, data, pair, _, _, _ = self.fixture()
        r = compare(f.receipt, "held-out", require_frozen_setup=True)
        self.assertEqual(r["plan_version"], 2)
        self.assertTrue(r["frozen_setup"]["setup_metadata_bound"])
        self.assertFalse(r["frozen_setup"]["setup_verified"])
        self.assertEqual(r["frozen_setup"]["calibration_sha256"], data["calibration"]["record"]["sha256"])
        self.assertEqual(r["frozen_setup"]["as_built_sha256"], data["as_built"]["record"]["sha256"])
        self.assertTrue(r["prediction_model_bound"])
        self.assertFalse(r["hardware_verified"])
        self.assertEqual(set(r["score"]["lanes"]), set(ADDER.output_channels))

    def test_rehashed_setup_and_calibration_drift_refuse_before_runner(self):
        f, data, pair, put, doc, setup = self.fixture()
        with patch("scripts.compare_scoped_physical_capture.predict") as runner:
            setup["actual_source_load_basis"] = "changed after freeze"
            put(data["protocol"]["procedure"], json.dumps(setup).encode())
            f.write(data)
            with self.assertRaisesRegex(ValueError, "Frozen setup"):
                compare(f.receipt, "held-out", require_frozen_setup=True)
            # Restore declared setup bytes, then attempt a changed condition.
            setup["actual_source_load_basis"] = "schema-only fixture"
            put(data["protocol"]["procedure"], json.dumps(setup).encode())
            pair["conditions"] = "changed after freeze"
            f.write(data)
            with self.assertRaisesRegex(ValueError, "conditions differ"):
                compare(f.receipt, "held-out", require_frozen_setup=True)
            pair["conditions"] = setup["conditions"]
            cal_record = data["calibration"]["record"]
            calibration = json.loads((f.home / cal_record["path"]).read_bytes())
            calibration["transport_basis"] = "changed after freeze"
            put(cal_record, json.dumps(calibration).encode())
            f.write(data)
            with self.assertRaisesRegex(ValueError, "Frozen setup"):
                compare(f.receipt, "held-out", require_frozen_setup=True)
            runner.assert_not_called()

    def test_explicit_v2_requirement_refuses_legacy(self):
        f, _, _, _ = test_compare_scoped_capture_models.ScopedCaptureModelDispatchTests.fixture(self, ADDER)
        with patch("scripts.compare_scoped_physical_capture.predict") as runner:
            with self.assertRaisesRegex(ValueError, "Require frozen setup plan v2"):
                compare(f.receipt, "held-out", require_frozen_setup=True)
            runner.assert_not_called()
