"""Exact synthetic steady-state receipt for two LP Filter2 conditions only."""
from hashlib import sha256
import json
from unittest import TestCase
from scripts.check_scoped_capture_filter2 import ROOT, TONES
from scripts.check_len_filter2_direct_causal import TONES as ORIGINAL
from scripts.check_len_filter2_causal_holdout import TONES as HOLDOUT
from scripts.scoped_capture_models import FILTER2_Q02, FILTER2_Q08
from scripts.scoped_capture_phasor_rehearsal import SETTLE, WINDOW, FRAMES, TRANSPORT, LATENCY, LIMIT


class ScopedCaptureFilter2RehearsalTests(TestCase):
    def test_exact_two_profile_synthetic_receipt(self):
        raw = (ROOT / "database/source-revision-audits/len-filter2-scoped-capture-rehearsal-422.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(), "6a38c913c82384024e1bb9337eb905d553e0e8151b719cff0c9956593565ded1")
        r = json.loads(raw)
        for key in ("short_settle_qualified", "transient_qualified", "DC_offset_qualified",
                    "whole_circuit_DSP_qualified", "hardware_verified", "original_vendor_model_qualified"):
            self.assertFalse(r[key])
        self.assertEqual(r["physical_fidelity"], "not_run")
        self.assertEqual([v["Q_resistance_fraction"] for v in r["profiles"]], [.2,.8])
        self.assertFalse({f for fs in TONES for f in fs} & {f for fs in ORIGINAL+HOLDOUT for f in fs})
        for row, model in zip(r["profiles"], (FILTER2_Q02, FILTER2_Q08)):
            self.assertEqual(row["model_schema"], model.schema)
            self.assertEqual(row["model_descriptor_sha256"], sha256(model.identity_bytes()).hexdigest())
            self.assertTrue(row["synthetic_capture"])
            self.assertEqual(row["tones_hz"], [list(fs) for fs in TONES])
            bound, result = row["bound_prediction"], row["result"]
            self.assertTrue(bound["prediction_model_bound"])
            self.assertEqual(bound["timestamped_input_sha256"], row["input_sha256"])
            self.assertEqual(bound["prediction_sha256"], result["prediction_sha256"])
            self.assertEqual(result["measured_sha256"], row["output_sha256"])
            self.assertEqual((result["frames"], result["score_start"], result["score_count"]),
                             (FRAMES, SETTLE, WINDOW))
            self.assertEqual((result["transport_delay_samples"], result["model_delay_samples"]),
                             (TRANSPORT, LATENCY))
            for lane in result["lanes"].values():
                self.assertEqual(lane["voltage_verdict"], "matched")
                self.assertLessEqual(lane["max_abs_voltage_error_v"], float(LIMIT))
            controls = row["negative_controls"]
            self.assertTrue(controls["swapped_header_refused"])
            for name in ("transport_shift", "model_shift", "swapped_values"):
                self.assertTrue(all(lane["voltage_verdict"] == "outside" for lane in controls[name].values()))
