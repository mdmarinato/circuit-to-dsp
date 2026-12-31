"""Review exact frozen synthetic independent AC evidence for six input lanes."""
from hashlib import sha256
import json
from unittest import TestCase
from scripts.check_scoped_capture_adder import ROOT, TONES
from scripts.check_scoped_adder_runner import TONES as PRIOR
from scripts.scoped_capture_models import ADDER
from scripts.scoped_capture_phasor_rehearsal import SETTLE, WINDOW, FRAMES, TRANSPORT, LATENCY, LIMIT


class ScopedCaptureAdderRehearsalTests(TestCase):
    def test_exact_adder_synthetic_receipt(self):
        raw = (ROOT / "database/source-revision-audits/len-adder-scoped-capture-rehearsal-413.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(), "50198c5d29763ad4baf5adbee8238de705aaef526a08e048cfedcdd0a4fdafa1")
        r = json.loads(raw)
        self.assertEqual(r["model_schema"], ADDER.schema)
        self.assertEqual(r["model_descriptor_sha256"], sha256(ADDER.identity_bytes()).hexdigest())
        self.assertTrue(r["synthetic_capture"])
        self.assertFalse(r["hardware_verified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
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
        self.assertEqual(tuple(result["lanes"]), ADDER.output_channels)
        for lane in result["lanes"].values():
            self.assertEqual(lane["voltage_verdict"], "matched")
            self.assertLessEqual(lane["max_abs_voltage_error_v"], float(LIMIT))
        controls = r["negative_controls"]
        self.assertTrue(controls["swapped_header_refused"])
        for name in ("transport_shift", "model_shift", "swapped_values"):
            self.assertTrue(all(lane["voltage_verdict"] == "outside" for lane in controls[name].values()))
