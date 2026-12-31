"""Conditional negative-reference current budget retains regulation refusals."""
from hashlib import sha256
import json
from unittest import TestCase
from scripts.check_super_svfs_negative_reference import ROOT,reference,deck

class SuperSVFsNegativeRefTest(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/super-svfs-negative-reference-626.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"0c3cf6b6f091dbd1e3b9278cbada13a71a13aa810bb10caad0e3ac40464874ef")
        r=json.loads(raw);self.assertEqual((r["cases"],r["numeric_passes"],r["passes"]),(60,60,33))
        self.assertEqual(sum(v["conditional_current_interval_exceeded"]for v in r["rows"]),27)
        self.assertGreater(r["wrong_R1_error_A"],.0066)
        self.assertTrue(r["source_manufacturer_grade_unknown"])
        self.assertFalse(r["actual_LM4040_and_protection_diode_voltage_and_temperature_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
    def test_current_budget(self):
        self.assertLess(reference(-10,10,(.5,.5))[1],0)
        self.assertGreater(reference(-13,10,(.5,.5))[1],.015)
        self.assertIn("Rfeed ref rail 150",deck(-12,10,(.5,.5)))
