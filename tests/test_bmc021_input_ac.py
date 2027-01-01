"""Conditional visible BMC021 input sum and removed-capacitor mutation."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc021_input_ac import ROOT,reference,LIMIT

class BMC021InputAcTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc021-input-ac-841.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"e77f69dd6cf0b1edf3f8ade3e86f4cbab58326dacde2f038a75a17475b237bae")
        r=json.loads(raw)
        self.assertEqual((r["passes"],len(r["rows"])),(360,360))
        self.assertLessEqual(max(q["error"]for q in r["rows"]),LIMIT)
        self.assertGreater(r["missing_cap_mutation_error"],.7)
        self.assertFalse(r["actual_pot_curve_or_opamp_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
    def test_reference_input_selectivity(self):
        self.assertEqual(reference((0.,1.),(0.,0.),0.,1000),0.)
        self.assertAlmostEqual(reference((0.,1.),(0.,0.),1.,1000).real,-.5)
        self.assertLess(abs(reference((1.,0.),(0.,0.),.5,1)),abs(reference((1.,0.),(0.,0.),.5,1000)))
