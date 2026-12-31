"""Closed native model registry and per-model frozen plans, synthetic metadata only."""
from copy import deepcopy
from decimal import Decimal
import json
from unittest import TestCase

from scripts.scoped_capture_models import MODELS, ATTENUVERTER, ADDER, BUS_DRIVER, resolve_model
from scripts.scoped_capture_plan import load_plan, bind_criteria, CLOCK, voltage_names
from scripts.scoped_capture_native import digest


def plan_doc(model, frames=256):
    return {
        "version": 1, "kind": model.plan_kind, "model_sha256": digest(model.identity_bytes()),
        "sample_rate_hz": 48000, "frames": frames,
        "input_channels": list(model.input_channels), "output_channels": list(model.output_channels),
        "voltage_semantics": "declared_ac_deviation_v",
        "window": {"start": 64, "count": 64, "transport_delay_samples": 2, "model_delay_samples": 64},
        "criteria": {CLOCK: {"operator": "<=", "unit": "s", "value": 1e-9}, **{
            k: {"operator": "<=", "unit": "V", "value": (i+1)*1e-5}
            for i, k in enumerate(voltage_names(model))
        }},
    }


class ScopedCaptureModelTests(TestCase):
    def test_exact_resolver_and_distinct_plan_shapes(self):
        for model, shape in zip(MODELS, ((2, 2), (6, 2), (2, 6))):
            with self.subTest(model=model.slug):
                self.assertIs(resolve_model(model.identity_bytes()), model)
                self.assertEqual((len(model.input_channels), len(model.output_channels)), shape)
                plan = load_plan(json.dumps(plan_doc(model)).encode(), model)
                self.assertEqual(tuple(plan.voltage_limits), model.output_channels)
                u = {k: {"unit": v["unit"], "value": Decimal("1e-10")} for k, v in plan.criteria.items()}
                _, voltages = bind_criteria(plan, plan.criteria, u)
                self.assertEqual(tuple(voltages), model.output_channels)

    def test_cross_model_and_missing_criteria_rejected(self):
        for model in (ADDER, BUS_DRIVER):
            doc = plan_doc(model)
            with self.assertRaises(ValueError):
                load_plan(json.dumps(doc).encode(), ATTENUVERTER)
            mutant = deepcopy(doc)
            mutant["criteria"].pop(voltage_names(model)[-1])
            with self.assertRaises(ValueError):
                load_plan(json.dumps(mutant).encode(), model)
            mutant = deepcopy(doc)
            mutant["output_channels"].reverse()
            with self.assertRaisesRegex(ValueError, "named channels"):
                load_plan(json.dumps(mutant).encode(), model)
        raw = json.loads(ADDER.identity_bytes())
        raw["source_sha256"] = "0"*64
        with self.assertRaisesRegex(ValueError, "descriptor differs"):
            resolve_model(json.dumps(raw).encode())
        raw["schema"] = "unknown"
        with self.assertRaisesRegex(ValueError, "Unsupported"):
            resolve_model(json.dumps(raw).encode())
