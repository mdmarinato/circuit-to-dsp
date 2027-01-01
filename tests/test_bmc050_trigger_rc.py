"""Check finite-edge trigger passive network and retain negative release."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc050_trigger_rc import ROOT
class BMC050TriggerRCTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc050-trigger-rc-942.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"f88da5d91d0d4c1f6758461fcf5e7c60ad5c7b924e5c9433d5d6ad56ae375aa3")
        r=json.loads(raw)
        self.assertEqual((r["passes"],len(r["rows"]),r["frames_per_case"]),(12,12,12000))
        self.assertAlmostEqual(r["tau_s"],.001)
        self.assertTrue(all(q["positive_peak_v"]>0>q["negative_peak_v"]for q in r["rows"]))
        self.assertGreater(r["halved_cap_mutant_error_v"],1)
        self.assertTrue(r["negative_release_is_conditional_not_permitted_CD4066_input_claim"])
        self.assertFalse(r["actual_switch_threshold_clamp_and_trigger_duration_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
