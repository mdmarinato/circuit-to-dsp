"""Imposed clamp branch can exceed nominal rail, not physical MCU proof."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc042_clamp import ROOT,oracle,LIMIT

class BMC042ClampTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc042-clamp-875.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"68b9c97673fe6ecd0ba41543bf8788798144151f5b9f35b40bb748eba579da90")
        r=json.loads(raw)
        self.assertEqual((r["tested"],r["passes"],r["above_nominal_rail_cases"]),(84,84,24))
        self.assertLessEqual(max(q["error_v"]for q in r["rows"]),LIMIT)
        self.assertGreater(r["missing_clamp_mutation_error_v"],1.8)
        self.assertTrue(r["imposed_drops_not_fitted_device_models"])
        self.assertFalse(r["actual_diode_IV_PIC_input_maximum_or_rail_regulation_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
    def test_clamped_and_open(self):
        self.assertEqual(oracle(5.,-12.,.6,.3)[0][0],0.)
        vals,state,current=oracle(5.,15.,.6,.3)
        self.assertEqual(state,"series_and_clamp_forward")
        self.assertEqual(vals[0],5.3)
        self.assertGreater(current,0.)
