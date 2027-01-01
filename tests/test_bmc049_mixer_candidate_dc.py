import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc049_mixer_candidate_dc import ROOT,PRIOR,LIMIT


class BMC049MixerCandidateDCTest(TestCase):
    def test_guarded_actual_candidate_and_refusals(self):
        raw=(ROOT/"database/source-revision-audits/bmc049-mixer-candidate-dc-693.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"031232a32ff91716c42da34fc686869e180c0310a1c233aa4337faa3b37a5aa4")
        r=json.loads(raw)
        self.assertEqual(r["prior_receipt_sha256"],PRIOR)
        self.assertEqual((r["cases"],r["passes"],r["ideal_guard_passes"],r["numeric_passes"]),(80,64,64,64))
        for x in r["rows"]:
            actual=max(abs(a-b) for a,b in zip(x["candidate_V"],x["ideal"]))
            self.assertEqual(actual<=LIMIT,x["numeric_pass"])
            self.assertEqual(x["numeric_pass"] and max(map(abs,x["ideal"]))<10,x["pass"])
        self.assertGreater(max(x["max_error_V"] for x in r["rows"] if not x["pass"]),14.)
        self.assertLess(max(x["max_error_V"] for x in r["rows"] if x["pass"]),.001)
        self.assertFalse(r["actual_output_saturation_and_supply_network_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
