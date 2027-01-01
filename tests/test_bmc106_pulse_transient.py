"""Exact receipt and analytic near-marginal transient reference."""
import json
from hashlib import sha256
from unittest import TestCase
import numpy as np
from scripts.check_bmc106_pulse_transient import ROOT,reference,stimulus
class BMC106PulseTransientTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc106-pulse-transient-984.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"e6ddd4e83967574b5ffffcbd067c0da7530d617336aa3ca170ad250c163ed19d")
        r=json.loads(raw)
        self.assertEqual((len(r["rows"]),r["passes"]),(6,6))
        self.assertEqual(r["original_ideal_refusals_retained"],31)
        x=stimulus()
        for q in r["rows"]:
            self.assertLessEqual(q["max_error_v"],r["limit_v"])
            w=reference(x,q["profile"],q["load_ohm"])
            self.assertEqual(w.shape,(9600,5))
            self.assertLessEqual(abs(np.max(np.abs(w))-q["max_abs_v"]),r["limit_v"])
        self.assertFalse(r["actual_TL064_slew_and_LED_and_rails_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
