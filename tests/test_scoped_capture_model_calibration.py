"""Every exact model has its own calibration declaration and full lane map."""
from copy import deepcopy
from decimal import Decimal
import json
from unittest import TestCase

from scripts.scoped_capture_models import ADDER, BUS_DRIVER
from scripts.scoped_capture_plan import load_plan, CLOCK
from scripts.scoped_capture_calibration import bind_calibration
from scripts.scoped_capture_native import digest
from test_scoped_capture_models import plan_doc


def calibration_doc(model, plan):
    return {
        "version": 1, "kind": model.calibration_kind,
        "instrument": "synthetic schema test only", "performed_utc": "2026-01-01T00:00:00Z",
        "clock_id": "synthetic clock", "channel_mapping": {name: f"test-channel-{i}"
            for i, name in enumerate(model.input_channels + model.output_channels)},
        "transport_delay_samples": plan.window.transport_delay,
        "transport_basis": "synthetic schema fixture", "voltage_semantics": "declared_ac_deviation_v",
        "baseline_method": "synthetic schema fixture",
        "uncertainty": {k: {"unit": v["unit"], "value": 1e-10 if k == CLOCK else 1e-6}
                        for k, v in plan.criteria.items()},
    }


def calibration_receipt(doc):
    raw = json.dumps(doc).encode()
    receipt = {"instrument": doc["instrument"], "performed_utc": doc["performed_utc"],
               "record": {"path": "synthetic-cal.json", "sha256": digest(raw)},
               "uncertainty": {k: {"unit": v["unit"], "value": Decimal(str(v["value"]))}
                               for k, v in doc["uncertainty"].items()}}
    return raw, receipt


class ScopedCaptureModelCalibrationTests(TestCase):
    def test_all_eight_lanes_without_substitution(self):
        for model in (ADDER, BUS_DRIVER):
            plan = load_plan(json.dumps(plan_doc(model)).encode(), model)
            doc = calibration_doc(model, plan)
            raw, receipt = calibration_receipt(doc)
            result = bind_calibration(raw, plan, receipt, plan.criteria)
            self.assertEqual(len(result["channel_mapping"]), 8)
            self.assertEqual(tuple(result["voltage_uncertainties"]), model.output_channels)
            self.assertFalse(result["calibration_verified"])

    def test_cross_model_calibration_missing_and_reused_hardware_channel(self):
        for model, other in ((ADDER, BUS_DRIVER), (BUS_DRIVER, ADDER)):
            plan = load_plan(json.dumps(plan_doc(model)).encode(), model)
            doc = calibration_doc(model, plan)
            for mutation in ("wrong kind", "missing lane", "reused channel"):
                bad = deepcopy(doc)
                if mutation == "wrong kind":
                    bad["kind"] = other.calibration_kind
                elif mutation == "missing lane":
                    del bad["channel_mapping"][model.output_channels[-1]]
                else:
                    bad["channel_mapping"][model.output_channels[-1]] = bad["channel_mapping"][model.input_channels[0]]
                raw, receipt = calibration_receipt(bad)
                with self.subTest(model=model.slug, mutation=mutation), self.assertRaises(ValueError):
                    bind_calibration(raw, plan, receipt, plan.criteria)
