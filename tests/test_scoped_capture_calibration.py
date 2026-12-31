"""Synthetic calibration declaration schema controls, not actual calibration."""
from copy import deepcopy
from decimal import Decimal
import json
from unittest import TestCase

from scripts.scoped_capture_attenuverter import digest
from scripts.scoped_capture_calibration import bind_calibration, KIND
import test_scoped_capture_plan
from scripts.scoped_capture_plan import CLOCK, VOLTAGE


class ScopedCaptureCalibrationTests(TestCase):
    def setUp(self):
        fixture = test_scoped_capture_plan.ScopedCapturePlanTests()
        fixture.setUp()
        self.plan = fixture.load()
        u = {CLOCK: {"unit": "s", "value": 1e-10},
             VOLTAGE[0]: {"unit": "V", "value": 1e-6},
             VOLTAGE[1]: {"unit": "V", "value": 2e-6}}
        self.doc = {
            "version": 1, "kind": KIND, "instrument": "synthetic schema fixture",
            "performed_utc": "2026-01-01T00:00:00Z", "clock_id": "fixture common clock",
            "channel_mapping": {"in1": "fixture1", "in2": "fixture2", "out1": "fixture3", "out2": "fixture4"},
            "transport_delay_samples": 2, "transport_basis": "synthetic delay metadata fixture",
            "voltage_semantics": "declared_ac_deviation_v", "baseline_method": "synthetic fixture",
            "uncertainty": u,
        }
        self.receipt = {"instrument": self.doc["instrument"], "performed_utc": self.doc["performed_utc"],
                        "record": {"path": "calibration.json", "sha256": ""},
                        "uncertainty": {k: {"unit": v["unit"], "value": Decimal(str(v["value"]))}
                                        for k, v in u.items()}}

    def bind(self, doc=None, receipt=None, rehash=True):
        raw = json.dumps(self.doc if doc is None else doc).encode()
        record = deepcopy(self.receipt if receipt is None else receipt)
        if rehash:
            record["record"]["sha256"] = digest(raw)
        return bind_calibration(raw, self.plan, record, self.plan.criteria)

    def test_explicit_distinct_lanes_and_no_calibration_claim(self):
        result = self.bind()
        self.assertEqual(set(result["channel_mapping"]), {"in1", "in2", "out1", "out2"})
        self.assertFalse(result["calibration_verified"])
        self.assertNotEqual(result["voltage_uncertainties"]["out1"],
                            result["voltage_uncertainties"]["out2"])

    def test_changed_hash_transport_units_baseline_or_channel_refused(self):
        with self.assertRaisesRegex(ValueError, "hash differs"):
            self.bind(rehash=False)
        for field, value in (("transport_delay_samples", 1), ("instrument", "other"),
                             ("voltage_semantics", "raw_absolute"), ("baseline_method", ""),
                             ("clock_id", ""), ("channel_mapping", {"in1": "fixture1"}),
                             ("channel_mapping", {"in1": "a", "in2": "A", "out1": "b", "out2": "c"})):
            d = deepcopy(self.doc); d[field] = value
            with self.subTest(field=field), self.assertRaises(ValueError):
                self.bind(d)
        receipt = deepcopy(self.receipt)
        receipt["uncertainty"][VOLTAGE[0]]["value"] = Decimal("0.000002")
        with self.assertRaisesRegex(ValueError, "uncertainty differs"):
            self.bind(receipt=receipt)
