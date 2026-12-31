"""Review six-observation synthetic evidence; preserve indistinguishable aliases."""
from hashlib import sha256
import json
from unittest import TestCase
from scripts.check_scoped_capture_bus_driver import ROOT, TONES
from scripts.check_scoped_bus_driver_runner import TONES as PRIOR
from scripts.scoped_capture_models import BUS_DRIVER
from scripts.scoped_capture_phasor_rehearsal import SETTLE, WINDOW, FRAMES, TRANSPORT, LATENCY, LIMIT


class ScopedCaptureBusDriverRehearsalTests(TestCase):
    def test_exact_six_observation_synthetic_receipt(self):
        raw = (ROOT / "database/source-revision-audits/len-bus-driver-scoped-capture-rehearsal-414.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(), "844a556bcb63d62fbec8f9d67b29afa734e7585f5d94c5d97cc79069772004b5")
        r = json.loads(raw)
        self.assertEqual(r["model_schema"], BUS_DRIVER.schema)
        self.assertEqual(r["model_descriptor_sha256"], sha256(BUS_DRIVER.identity_bytes()).hexdigest())
        self.assertTrue(r["synthetic_capture"])
        for key in ("hardware_verified", "whole_circuit_DSP_qualified", "actual_power_qualified",
                    "bus_interaction_qualified", "gate_threshold_qualified"):
            self.assertFalse(r[key])
        self.assertEqual(r["physical_fidelity"], "not_run")
        self.assertEqual(r["tones_hz"], [list(fs) for fs in TONES])
        self.assertFalse({f for fs in TONES for f in fs} & {f for fs in PRIOR for f in fs})
        bound, result = r["bound_prediction"], r["result"]
        self.assertTrue(bound["prediction_model_bound"])
        self.assertEqual(bound["timestamped_input_sha256"], r["input_sha256"])
        self.assertEqual(bound["prediction_sha256"], result["prediction_sha256"])
        self.assertEqual(result["measured_sha256"], r["output_sha256"])
        self.assertEqual((result["frames"], result["score_start"], result["score_count"]),
                         (FRAMES, SETTLE, WINDOW))
        self.assertEqual((result["transport_delay_samples"], result["model_delay_samples"]),
                         (TRANSPORT, LATENCY))
        self.assertEqual(set(result["lanes"]), set(BUS_DRIVER.output_channels))
        for lane in result["lanes"].values():
            self.assertEqual(lane["voltage_verdict"], "matched")
            self.assertLessEqual(lane["max_abs_voltage_error_v"], float(LIMIT))
        controls = r["negative_controls"]
        self.assertTrue(controls["swapped_header_refused"])
        for name in ("transport_shift", "model_shift", "cross_bus_swapped_values"):
            self.assertTrue(all(lane["voltage_verdict"] == "outside" for lane in controls[name].values()))
        self.assertEqual({k for k, v in controls["swapped_values"].items() if v["voltage_verdict"] == "outside"},
                         {"busgate", "cvfront"})
        # Closed buffer/terminal aliases and near-identical signals make some
        # value permutations numerically indistinguishable; do not claim every
        # possible wiring swap is detected merely from the numeric score.
        self.assertEqual(result["lanes"]["buscv"], result["lanes"]["cvbusbuffer"])
        self.assertEqual(result["lanes"]["busgate"], result["lanes"]["gatebusbuffer"])
