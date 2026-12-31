import itertools
import json
from pathlib import Path
from unittest import TestCase
from scripts.check_len_adder_signal_reference import deck

ROOT=Path(__file__).resolve().parents[1]

class AdderMasksTests(TestCase):
    def test_normal_contacts_and_active_stimulus_are_explicit(self):
        for mask in itertools.product((False,True),repeat=6):
            for driver in range(1,7):
                d=deck("M74","M72",mask,driver,12)
                for i,plug in enumerate(mask,1):
                    self.assertIn(f"RB{i} in{i} 0 1Meg",d)
                    if plug:
                        self.assertIn(f"VS{i} s{i} 0 AC {int(i==driver)}",d)
                        self.assertNotIn(f"VNORM{i} ",d)
                    else:
                        self.assertIn(f"VNORM{i} in{i} 0 0",d)
                        self.assertNotIn(f"VS{i} ",d)
    def test_exhaustive_actual_mask_receipt(self):
        r=json.loads((ROOT/"database/source-revision-audits/len-adder-masks-205.json").read_text())
        self.assertEqual((r["mask_count"],r["basis_cases"],r["AC_output_observations"]),(64,768,10752))
        self.assertEqual((r["active_basis_cases"],r["pass_basis_cases"]),(384,768))
        expected={(rail,"".join(map(str,b)),driver) for rail in (12,15)
                  for b in itertools.product((0,1),repeat=6) for driver in range(1,7)}
        self.assertEqual({(v["rail_v"],v["mask"],v["driver"]) for v in r["results"]},expected)
        for v in r["results"]:
            self.assertEqual(v["expected_active"],v["mask"][v["driver"]-1]=="1")
            self.assertEqual(v["active_output"],(v["driver"]-1)//3+1)
            self.assertTrue(v["passed"])
        self.assertEqual(r["max_idle_v"],0)
        self.assertFalse(r["whole_circuit_DSP_qualified"])
