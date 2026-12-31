"""Unchanged source/loading boundary must retain out-of-domain refusals."""
import json
from pathlib import Path
from unittest import TestCase
from scripts.check_len_buff_mult_loading_holdout import changed_deck, SCENARIOS
from scripts.check_len_buff_mult_tl074 import deck

ROOT=Path(__file__).resolve().parents[1]

class LenBuffMultLoadingTest(TestCase):
    def test_exact_nominal_and_changed_boundaries(self):
        original=deck("MODEL",(True,True),0,12)
        self.assertEqual(changed_deck("MODEL",0,12,"nominal"),original)
        for scenario,(source,loads) in SCENARIOS.items():
            d=changed_deck("MODEL",0,12,scenario)
            self.assertIn(f"RSA sa in1 {source}\n",d)
            self.assertIn(f"RSB sb in2 {source}\n",d)
            self.assertTrue(all(f"Rload{i} o{i} 0 {v}\n" in d for i,v in enumerate(loads,1)))
            self.assertIn("XU6 in2 o6 vplus vminus raw6 TL074",d)

    def test_refusals_are_not_retuned(self):
        r=json.loads((ROOT/"database/source-revision-audits/len-buff-mult-loading-197.json").read_text())
        self.assertEqual(r["observation_count"],420)
        self.assertEqual([x["native_passed"] for x in r["summary"]],[84,84,48,0,0])
        self.assertEqual([x["JS_passed"] for x in r["summary"]],[84,84,48,0,0])
        self.assertFalse(r["retuned"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
