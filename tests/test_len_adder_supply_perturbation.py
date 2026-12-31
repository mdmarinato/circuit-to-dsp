import json
from pathlib import Path
from unittest import TestCase
from scripts.check_len_adder_supply_perturbation import supply_deck

ROOT=Path(__file__).resolve().parents[1]

class AdderSupplyPerturbationTests(TestCase):
    def test_rail_and_signal_stimuli_are_distinct(self):
        d=supply_deck("M74","M72",12,"supply_positive",True)
        self.assertIn("VP vplus 0 12 AC 1",d)
        self.assertIn("VN vminus 0 -12 AC 0",d)
        self.assertIn("VS1 s1 0 AC 0",d)
        self.assertIn("C3 vplus 0",d)
        sig=supply_deck("M74","M72",12,"signal_4",False)
        self.assertIn("VP vplus 0 12 AC 0",sig)
        self.assertIn("VS4 s4 0 AC 1",sig)
        self.assertNotIn("C3 vplus 0",sig)
        with self.assertRaises(ValueError):supply_deck("M74","M72",12,"unknown",True)
    def test_actual_ideal_rail_current_delta_is_not_physical_psrr(self):
        r=json.loads((ROOT/"database/source-revision-audits/len-adder-supply-perturbation-225.json").read_text())
        self.assertEqual(r["AC_vector_observations"],448)
        self.assertEqual(len(r["results"]),8)
        self.assertTrue(all(v["ideal_cap_delta_pass"] and v["max_output_with_without_caps_v"]==0 for v in r["results"]))
        for v in r["results"]:
            if v["drive"].startswith("supply"):
                self.assertGreater(min(v["max_output_v_by_port"]),0)
                self.assertLess(max(v["max_output_v_by_port"]),1.6e-5)
            else:
                side=0 if v["drive"]=="signal_1" else 1
                self.assertEqual(v["max_output_v_by_port"][1-side],0)
        self.assertFalse(r["physical_PSRR_qualified"])
        self.assertFalse(r["indicator_branch_included"])
        self.assertFalse(r["shared_package_coupling_qualified"])
