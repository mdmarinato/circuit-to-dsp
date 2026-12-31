"""Review frozen actual synthetic evidence without requiring private CAD/model files."""
from hashlib import sha256
import json
from unittest import TestCase
from scripts.check_scoped_capture_attenuverter import (
    ROOT, TONES, AMPS, PHASES, SETTLE, WINDOW, FRAMES, TRANSPORT, LATENCY, LIMIT,
)
from scripts.scoped_capture_attenuverter import identity_bytes
from scripts.check_scoped_attenuverter_runner import TONES as PRIOR_RUNNER
from scripts.check_scoped_attenuverter_simultaneous import TONES as PRIOR_HOST


class ScopedCaptureRehearsalEvidenceTests(TestCase):
    def test_exact_synthetic_rehearsal_and_retained_controls(self):
        raw = (ROOT / "database/source-revision-audits/len-attenuverter-scoped-capture-rehearsal-402.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(), "ada1b9d8d7e31a2676014b62f535e1ed8145934a78b6d824504a268b85effeff")
        r = json.loads(raw)
        self.assertEqual(r["scope"], "synthetic_independent_translated_AC_steady_state_rehearsal")
        self.assertTrue(r["synthetic_capture"])
        for flag in ("whole_circuit_DSP_qualified", "hardware_verified",
                     "independence_of_physical_capture_verified", "original_vendor_model_qualified"):
            self.assertFalse(r[flag])
        self.assertEqual(r["physical_fidelity"], "not_run")
        self.assertEqual(r["tones_hz"], [list(fs) for fs in TONES])
        self.assertEqual(r["amplitudes_v"], list(AMPS))
        self.assertEqual(r["phases_rad"], list(PHASES))
        previous = {f for fs in PRIOR_RUNNER + PRIOR_HOST for f in fs}
        self.assertFalse({f for fs in TONES for f in fs} & previous)
        bound = r["bound_prediction"]
        self.assertTrue(bound["prediction_model_bound"])
        self.assertEqual(bound["model_sha256"], sha256(identity_bytes()).hexdigest())
        self.assertEqual(bound["timestamped_input_sha256"], r["input_sha256"])
        result = r["result"]
        self.assertEqual(result["prediction_sha256"], bound["prediction_sha256"])
        self.assertEqual(result["measured_sha256"], r["output_sha256"])
        self.assertEqual((result["frames"], result["score_start"], result["score_count"]),
                         (FRAMES, SETTLE, WINDOW))
        self.assertEqual((result["transport_delay_samples"], result["model_delay_samples"]),
                         (TRANSPORT, LATENCY))
        self.assertEqual(set(result["lanes"]), {"out1", "out2"})
        for lane in result["lanes"].values():
            self.assertEqual(lane["voltage_verdict"], "matched")
            self.assertLessEqual(lane["max_abs_voltage_error_v"], float(LIMIT))
            self.assertEqual(lane["limit_v"], float(LIMIT))
        controls = r["negative_controls"]
        self.assertTrue(controls["swapped_header_refused"])
        for name in ("transport_shift", "model_shift", "swapped_values"):
            self.assertEqual(set(controls[name]), {"out1", "out2"})
            for lane in controls[name].values():
                self.assertEqual(lane["voltage_verdict"], "outside")
                self.assertGreater(lane["max_abs_voltage_error_v"], float(LIMIT))
