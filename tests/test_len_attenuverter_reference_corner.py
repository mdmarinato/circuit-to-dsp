import json
from pathlib import Path
from unittest import TestCase
from scripts.check_len_attenuverter_reference_corner import fixed_corner,EXPRESSION,BRANCHES

ROOT=Path(__file__).resolve().parents[1]

class AttenuverterReferenceCornerTests(TestCase):
    def test_exact_constant_if_selection_only(self):
        original="C1 a b 10n TC=0,0\n"+EXPRESSION+"\n.ENDS"
        for tol,value in BRANCHES.items():
            self.assertEqual(fixed_corner(original,tol),"C1 a b 10n TC=0,0\nR_R19 V+ FB_TEMP "+value+"\n.ENDS")
        with self.assertRaises(ValueError):fixed_corner(original,2)
        with self.assertRaises(ValueError):fixed_corner(original.replace("162223.6","162200"),0)
    def test_actual_secondary_refusal_not_hidden(self):
        r=json.loads((ROOT/"database/source-revision-audits/len-attenuverter-reference-corner-237.json").read_text())
        self.assertTrue(r["original_native_and_ps_refused"])
        self.assertEqual(len(r["operating_points"]),36)
        self.assertEqual(r["observed_count"],0)
        for v in r["operating_points"]:
            self.assertEqual(v["observation"]["status"],"refused")
            self.assertTrue(any("unknown parameter (tc)" in d for d in v["observation"]["diagnostics"]))
        self.assertFalse(r["original_vendor_model_qualified"])
        self.assertFalse(r["actual_reference_in_circuit_qualified"])
