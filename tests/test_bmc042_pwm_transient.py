"""Forced PWM reconstruction signal, not original PIC firmware."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc042_pwm_transient import ROOT,reference,stimulus,LIMIT,FRAMES

class BMC042PwmTransientTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc042-pwm-transient-872.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"96992ebc793d1d9ae98f9d44534d99cd2500fb822cb9bb4522fe9ac34cf99848")
        r=json.loads(raw)
        self.assertEqual((r["passes"],len(r["rows"]),r["frames_per_case"]),(18,18,8192))
        self.assertLessEqual(max(q["max_error_v"]for q in r["rows"]),LIMIT)
        self.assertGreater(r["wrong_filter_resistor_error_v"],3.)
        self.assertFalse(r["actual_firmware_PWM_schedule_and_bit_depth_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
    def test_zero_initial_and_bounded_input(self):
        x=stimulus(1000,.5)
        self.assertEqual(x[0],0.)
        self.assertEqual(set(x),{0.,5.})
        y=reference(0.,x)
        self.assertEqual(y.shape,(FRAMES,3))
        self.assertTrue((y[0]==0).all())
