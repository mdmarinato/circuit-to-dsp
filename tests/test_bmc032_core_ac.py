"""Original conditional two-integrator loop response and ideal pole scope."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc032_core_ac import ROOT,parameters,LIMIT

class BMC032CoreAcTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc032-core-ac-862.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"2e21d1c96ae1a840f46889b09802bf90ec5e866a8e6347c92d3e0dfb2274b2fc")
        r=json.loads(raw)
        self.assertEqual((r["passes"],len(r["rows"])),(180,180))
        self.assertLessEqual(max(q["max_error"]for q in r["rows"]),LIMIT)
        self.assertGreater(r["wrong_integrator_input_error"],.16)
        self.assertTrue(r["all_ideal_poles_negative_real"])
        self.assertFalse(r["physical_pot_tracking_or_opamp_loop_stability_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
    def test_positive_derived_poles_and_range(self):
        for freq in (0.,1.):
            for res in (0.,1.):
                alpha,beta,k,omega,q=parameters(freq,res)
                self.assertTrue(min(alpha,beta,k,omega,q)>0)
        self.assertGreater(parameters(0.,.5)[3],parameters(1.,.5)[3])
