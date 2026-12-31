import json
from pathlib import Path
from unittest import TestCase
from scripts.check_len_adder_signal_reference import deck

ROOT=Path(__file__).resolve().parents[1]

class AdderLoadingTests(TestCase):
    def test_external_boundary_change_keeps_circuit_values(self):
        a=deck("M74","M72",(True,)*6,1,12)
        b=deck("M74","M72",(True,)*6,1,12,source_ohm=100,loads=(10000,1000000))
        for i in range(1,7):
            self.assertIn(f"RS{i} s{i} in{i} 100",b)
            self.assertIn(f"RB{i} in{i} 0 1Meg",b)
        self.assertIn("RL1 out1 0 10000",b);self.assertIn("RL2 out2 0 1000000",b)
        self.assertIn("CCOMP1 raw1 inv1 5.6p",a);self.assertIn("CCOMP1 raw1 inv1 5.6p",b)
        for kwargs in ({"source_ohm":0},{"source_ohm":float("nan")},{"loads":(10000,-1)}):
            with self.assertRaises(ValueError):deck("M74","M72",(True,)*6,1,12,**kwargs)
    def test_actual_loading_refusals_are_not_waived(self):
        r=json.loads((ROOT/"database/source-revision-audits/len-adder-loading-210.json").read_text())
        self.assertEqual((r["basis_cases"],r["AC_output_observations"]),(72,1008))
        for b,expected in zip(r["boundaries"],(12,0,0,0,12,12)):
            cases=[v for v in r["results"] if [v["source_ohm"],*v["load_ohm"]]==b]
            self.assertEqual(len(cases),12)
            self.assertEqual(sum(v["pass"] for v in cases),expected)
        baseline=[v for v in r["results"] if v["exact_fitted_boundary"]]
        self.assertEqual(len(baseline),12)
        self.assertTrue(all(v["pass"] for v in baseline))
        self.assertFalse(r["whole_circuit_DSP_qualified"])
