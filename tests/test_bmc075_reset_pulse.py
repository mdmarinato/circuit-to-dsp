"""Force the passive pulse independently of unqualified actual switching."""
import itertools
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc075_reset_pulse import ROOT,PRIOR,AMPLITUDES,RAMPS,THRESHOLD


class BMC075ResetPulseTest(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc075-reset-pulse-738.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"d893373fdd2c19879db42b96744721683d591d431bc015b77c44e5fe889f37b4")
        r=json.loads(raw)
        self.assertEqual(r["prior_receipt_sha256"],PRIOR)
        self.assertEqual((r["passes"],r["frames"],r["sample_rate_hz"]),(12,4096,192000))
        self.assertEqual(r["nominal_threshold_v"],THRESHOLD)
        self.assertAlmostEqual(r["tau_s"],.001)
        self.assertEqual({(x["forced_post_diode_amplitude_v"],x["ramp_frames"])for x in r["rows"]},set(itertools.product(AMPLITUDES,RAMPS)))
        for row in r["rows"]:
            self.assertLessEqual(row["max_error_v"],r["limit_v"])
            self.assertEqual(row["observed_above_reference_threshold_frames"],row["expected_above_reference_threshold_frames"])
        self.assertGreater(r["wrong_shunt_error_v"],3.)
        self.assertFalse(r["actual_comparator_pulse_timing_and_diode_qualified"])
        self.assertFalse(r["actual_CD4066_switch_logic_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
