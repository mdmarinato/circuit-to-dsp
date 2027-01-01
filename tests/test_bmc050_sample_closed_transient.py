"""Check closed-phase finite ramps in both explicitly distinct tap hypotheses."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc050_sample_closed_transient import ROOT,TAPS,CORNERS,LOADS
class BMC050ClosedTransientTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc050-sample-closed-transient-945.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"fd39f6ac034d9d0049cb8a06f3ea3172096bda461b1c33212792c90e4a6547e1")
        r=json.loads(raw)
        self.assertEqual((r["passes"],len(r["rows"]),r["frames_per_case"]),(12,12,19200))
        self.assertEqual(len({(q["tap_hypothesis"],q["imposed_constant_switch_ohm"],q["slew_track_ohm"],tuple(q["output_loads_ohm"]))for q in r["rows"]}),len(TAPS)*len(CORNERS)*len(LOADS))
        self.assertTrue(all(q["max_error_v"]<=r["limit_v"]for q in r["rows"]))
        self.assertIsNone(r["actual_sample_tap"])
        self.assertFalse(r["actual_switch_closed_duration_charge_injection_and_leakage_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
