"""Verify all source ladder codes, full-scale endpoint and ideal loading."""
import json
from unittest import TestCase
from scripts.check_bmc077_ladder_codes import ROOT,reference,bits
class BMC077LadderCodeTests(TestCase):
    def test_receipt(self):
        r=json.loads((ROOT/"database/source-revision-audits/bmc077-ladder-codes-1156.json").read_text())
        self.assertEqual((len(r["rows"]),r["passes"],len(r["groups"])),(384,384,6))
        for q in r["rows"]:
            self.assertEqual(q["bits_MSB_first"],bits(q["code"]))
            w=reference(q["code"],q["forced_high_v"],q["imposed_ladder_load_ohm"])
            self.assertLessEqual(abs(q["actual_v"]-w),r["limit_v"])
        self.assertTrue(all(q["strictly_monotonic"]for q in r["groups"]))
        self.assertEqual(reference(63,5,None),4.921875)
        self.assertFalse(r["actual_CD4050_output_impedance_resistor_tolerance_and_TL072_input_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
