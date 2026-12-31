"""Preserve vendor-model refusal and the separately executed diagnostic."""
import json
from pathlib import Path
from unittest import TestCase
from scripts.check_len_buff_mult_tl074 import translate_linear_poly, deck, SOURCE_SHA, MODEL_SHA

ROOT=Path(__file__).resolve().parents[1]

class LenBuffMultTL074Test(TestCase):
    def test_translation_matches_only_known_linear_statements(self):
        model=("EGND 99  0 POLY(2) (3,0) (4,0) 0 .5 .5\n"
               "FB    7 99 POLY(5) VB VC VE VLP VLN 0 4.715E6 -5E6 5E6 5E6 -5E6\n")
        translated=translate_linear_poly(model)
        self.assertNotIn("POLY",translated)
        self.assertIn("0.5*V(3,0)+0.5*V(4,0)",translated)
        self.assertIn("4.715E6*I(VB)-5E6*I(VC)+5E6*I(VE)+5E6*I(VLP)-5E6*I(VLN)",translated)
        with self.assertRaises(ValueError):translate_linear_poly(model.replace("4.715E6","4E6"))
        with self.assertRaises(ValueError):translate_linear_poly(model+model)

    def test_feedback_nodes_and_normalization_are_explicit(self):
        normal=deck("MODEL",(True,False),0,12)
        both=deck("MODEL",(True,True),1,15)
        self.assertIn("Vnormal in2 in1 0",normal)
        self.assertIn("XU6 in2 o6 vplus vminus raw6 TL074",normal)
        self.assertIn("Rseries6 raw6 o6 270",normal)
        self.assertNotIn("Vnormal",both)
        self.assertIn("VB sb 0 AC 1",both)

    def test_actual_model_comparison_is_not_promoted(self):
        r=json.loads((ROOT/"database/source-revision-audits/len-buff-mult-tl074-190.json").read_text())
        self.assertEqual((r["source_sha256"],r["manufacturer_model_sha256"]),(SOURCE_SHA,MODEL_SHA))
        self.assertEqual(r["original_model_observed"]["status"],"refused")
        self.assertFalse(r["original_model_observed"]["translation_verified_against_unmodified_model"])
        self.assertEqual(r["variant"],"explicit_linear_POLY_translation")
        self.assertFalse(r["DSP_qualified"])
        for a in r["rails_v"].values():
            self.assertEqual(a["output_AC_values"],144)
            self.assertGreater(a["max_abs_phase_deviation_deg"],.3)
