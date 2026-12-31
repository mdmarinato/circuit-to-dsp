import json
from pathlib import Path
from unittest import TestCase
from scripts.check_len_attenuverter_reference_fixed_temp import normalize,CAPS
from scripts.check_len_attenuverter_reference_corner import EXPRESSION

ROOT=Path(__file__).resolve().parents[1]

class AttenuverterReferenceFixedTempTests(TestCase):
    def test_only_exact_five_zero_cap_annotations_are_removed(self):
        model="\n".join([EXPRESSION,*(c+"  TC=0,0 " for c in CAPS),"R1 a b 1k TC=0,0"])
        result=normalize(model,0)
        self.assertIn("R_R19 V+ FB_TEMP 162223.6",result)
        self.assertIn("R1 a b 1k TC=0,0",result)
        for c in CAPS:self.assertIn(c+" ",result)
        self.assertFalse(any(l.startswith("C") and "TC=" in l for l in result.splitlines()))
        with self.assertRaises(ValueError):normalize(model.replace("400nF","401nF"),0)
    def test_actual_fixed_temperature_model_pathologies_retained(self):
        r=json.loads((ROOT/"database/source-revision-audits/len-attenuverter-reference-fixed-temp-238.json").read_text())
        self.assertEqual((len(r["operating_points"]),r["observed_count"]),(18,18))
        self.assertEqual(r["zero_capacitor_annotations_removed"],5)
        self.assertEqual(sum(v["diagnostic_consistent"] for v in r["operating_points"]),11)
        high=[v for v in r["operating_points"] if v["current_a"]==.01 and v["model_TOL"] in (-1,0)]
        self.assertEqual(len(high),2)
        self.assertTrue(all(v["observation"]["values"]["ref"]>1000 and not v["diagnostic_consistent"] for v in high))
        self.assertTrue(all(not v["initial_corner_matches_datasheet_B"] for v in r["operating_points"] if v["model_TOL"]==-1))
        self.assertFalse(r["original_vendor_model_qualified"])
        self.assertFalse(r["actual_reference_in_circuit_qualified"])
