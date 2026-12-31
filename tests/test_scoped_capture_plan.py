"""Synthetic plan metadata controls, not operator-declared physical evidence."""
from copy import deepcopy
from decimal import Decimal
from fractions import Fraction
import json
from unittest import TestCase

from scripts.scoped_capture_attenuverter import identity_bytes, digest
from scripts.scoped_capture_plan import load_plan, bind_criteria, PLAN_KIND, CLOCK, VOLTAGE


class ScopedCapturePlanTests(TestCase):
    def setUp(self):
        self.doc = {
            "version": 1, "kind": PLAN_KIND, "model_sha256": digest(identity_bytes()),
            "sample_rate_hz": 48000, "frames": 52864,
            "input_channels": ["in1", "in2"], "output_channels": ["out1", "out2"],
            "voltage_semantics": "declared_ac_deviation_v",
            "window": {"start": 48000, "count": 4800, "transport_delay_samples": 2,
                       "model_delay_samples": 64},
            "criteria": {CLOCK: {"operator": "<=", "unit": "s", "value": 1e-9},
                         VOLTAGE[0]: {"operator": "<=", "unit": "V", "value": .00003},
                         VOLTAGE[1]: {"operator": "<=", "unit": "V", "value": .00004}},
        }

    def load(self, doc=None):
        return load_plan(json.dumps(self.doc if doc is None else doc).encode())

    def test_exact_named_frozen_plan_and_uncertainty(self):
        p = self.load()
        self.assertEqual((p.frames, p.window.start, p.window.count), (52864, 48000, 4800))
        u = {k: {"unit": v["unit"], "value": Decimal("1e-10")} for k, v in p.criteria.items()}
        clock, volts = bind_criteria(p, deepcopy(p.criteria), u)
        self.assertEqual(clock, Fraction(1, 10**10))
        self.assertEqual(set(volts), {"out1", "out2"})
        self.assertEqual(p.voltage_limits["out2"], Fraction(4, 100000))
        changed = deepcopy(p.criteria)
        changed[VOLTAGE[1]]["value"] = Decimal(".000041")
        with self.assertRaisesRegex(ValueError, "differ from hashed plan"):
            bind_criteria(p, changed, u)
        del u[VOLTAGE[1]]
        with self.assertRaisesRegex(ValueError, "uncertainty"):
            bind_criteria(p, p.criteria, u)

    def test_plan_rejects_changed_model_lanes_delay_rate_and_semantics(self):
        for field, value in (("model_sha256", "0" * 64), ("sample_rate_hz", 44100),
                             ("input_channels", ["in2", "in1"]), ("output_channels", ["out1"]),
                             ("frames", 52800), ("voltage_semantics", "raw_absolute")):
            mutated = deepcopy(self.doc)
            mutated[field] = value
            with self.subTest(field=field), self.assertRaises(ValueError):
                self.load(mutated)
        for k, v in (("model_delay_samples", 63), ("transport_delay_samples", -1), ("start", True)):
            mutated = deepcopy(self.doc)
            mutated["window"][k] = v
            with self.subTest(k=k), self.assertRaises(ValueError):
                self.load(mutated)
        raw = json.dumps(self.doc).replace('"version": 1', '"version": 1, "version": 1')
        with self.assertRaises(ValueError):
            load_plan(raw.encode())
