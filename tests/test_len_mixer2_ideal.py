import json
from pathlib import Path
from unittest import TestCase
from scripts.check_len_mixer2_ideal import deck,expected,FRACTIONS,PATTERNS

ROOT=Path(__file__).resolve().parents[1]

class Mixer2IdealTests(TestCase):
    def test_literal_signal_boundaries_and_loaded_pots(self):
        d=deck((True,)*6,False,FRACTIONS[0],0)
        self.assertIn("CFA1 s1 gain1 5.6p",d)
        self.assertIn("CFB2 t2 raw2 5.6p",d)
        self.assertIn("Vnormal norm1 out1 0",d)
        self.assertIn("R15 norm1 s2 100k",d)
        self.assertIn("Cdet1 det1 0 100n",d)
        self.assertNotIn("D3 raw1",d)
        opened=expected((True,)*6,True,FRACTIONS[0],0)
        normal=expected((True,)*6,False,FRACTIONS[0],0)
        self.assertEqual(abs(opened[:,5]).max(),0)
        self.assertGreater(abs(normal[:,5]).max(),0)

    def test_actual_selected_mask_results_and_compensation_control(self):
        r=json.loads((ROOT/"database/source-revision-audits/len-mixer2-ideal-259.json").read_text())
        self.assertEqual((r["basis_cases"],r["AC_probe_observations"],r["passed"]),(384,16128,384))
        self.assertEqual(len(r["input_masks"]),16)
        self.assertEqual(len(PATTERNS),16)
        self.assertLess(r["max_error_v"],3e-8)
        self.assertTrue(r["negative_control"]["refused"])
        self.assertGreater(r["negative_control"]["max_error_v"],.05)
        self.assertFalse(r["all_input_masks_tested"])
        self.assertFalse(r["actual_indicator_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
