"""Loaded bias divider DC evidence with original resistor mutation."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc021_bias_dc import ROOT,reference,LIMIT

class BMC021BiasDcTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc021-bias-dc-842.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"b0a1b9fca9409c87962672cc1721b9429d3637ac207b8d449db9b8b2d28f4ad1")
        r=json.loads(raw)
        self.assertEqual((r["passes"],len(r["rows"])),(150,150))
        self.assertLessEqual(max(q["error_v"]for q in r["rows"]),LIMIT)
        self.assertGreater(r["wrong_manual_resistor_error_v"],2.)
        self.assertFalse(r["actual_pot_or_amplifier_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
    def test_electrical_midpoint_and_endpoints(self):
        self.assertEqual(reference(.5,0.,0.,0.)[0],-0.)
        self.assertAlmostEqual(reference(0.,0.,0.,0.)[0],6.,places=4)
        self.assertAlmostEqual(reference(1.,0.,0.,0.)[0],-6.,places=4)
