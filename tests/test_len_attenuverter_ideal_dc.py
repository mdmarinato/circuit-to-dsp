import json
from pathlib import Path
from unittest import TestCase
from scripts.check_len_attenuverter_ideal_dc import loaded_offset,dc_deck,expected,BOUNDARIES

ROOT=Path(__file__).resolve().parents[1]

class AttenuverterIdealDCTests(TestCase):
    def test_offset_wiper_is_loaded_not_an_ideal_unloaded_fraction(self):
        self.assertEqual(loaded_offset(.5),0)
        self.assertLess(abs(loaded_offset(.1)),4)
        self.assertAlmostEqual(loaded_offset(.1),-loaded_offset(.9))
        with self.assertRaises(ValueError):loaded_offset(0)
        g,q,v=BOUNDARIES[0]
        d=dc_deck((True,True,True),g,q,v)
        self.assertIn("VIN1 in1 0 DC -2",d)
        self.assertIn("R6 off1 sum1b 200k",d)
        self.assertTrue(any(row.startswith("RV2TOP refp off1 90000") for row in d))
        self.assertNotIn("VNOUT1 norm1 out1 0",d)
        self.assertEqual(expected((False,False,False),g,q,v)[0],5)
        self.assertEqual(expected((False,False,False),g,q,v)[1],5)
    def test_actual_dc_receipt_keeps_ideal_rail_violations(self):
        r=json.loads((ROOT/"database/source-revision-audits/len-attenuverter-ideal-dc-231.json").read_text())
        self.assertEqual((r["cases"],r["DC_observations"],r["passed"]),(24,192,24))
        self.assertEqual(r["outside_nominal_rail_cases"],5)
        self.assertEqual(sum(v["ideal_raw_exceeds_nominal_rail"] for v in r["results"]),5)
        self.assertLess(r["max_error_v"],r["absolute_limit_v"])
        self.assertFalse(r["actual_reference_qualified"])
        self.assertFalse(r["actual_TL074_qualified"])
        self.assertFalse(r["clipping_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
