"""Conditional header roles do not promote actual external hardware."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_len_noise_sh_header_boundary import ROOT,identify

class LenNoiseSHHeaderBoundaryTest(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/len-noise-sh-header-boundary-540.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"c4815cbd44bc0721d10d7295c60978af23a1ee6dad68407124f70214d175a189")
        r=json.loads(raw);m=r["conditional_mapping"]
        self.assertEqual(len(m["same_literal_header_number_name_pairs"]),24)
        self.assertEqual([(j["jack_tip"],j["conditional_source_back_role"],j["conditional_guide_back_role"])for j in m["jack_roles"]],
            [("J5.T",["IN-SAMPLE"],["IN-SAMPLE"]),("J6.T",["INOUT-TRIG"],["OUT-HOLD"]),
             ("J7.T",["OUT-NOISE"],["INOUT-TRIG"]),("J8.T",["OUT-HOLD"],["OUT-NOISE"])])
        self.assertEqual([x["conditional_back_labels"]for x in m["control_pot_roles"]if x["pot"]=="RV8"],[["RV-SLEW-1"],["RV-SLEW-2"],["RV-SLEW-2"]])
        self.assertEqual(r["manufacturer_template_observed_component_board_widths_HP"],[8,10])
        self.assertFalse(r["exact_author_external_4HP_mating_and_control_board_verified"]);self.assertFalse(r["whole_circuit_DSP_qualified"])
    def test_ambiguous_or_incomplete_header_refused(self):
        with self.assertRaisesRegex(ValueError,"Header name/number"):
            identify([{"pins":[{"reference":"J9","pin":"1","pin_name":"P5_3"},{"reference":"J10","pin":"1","pin_name":"P5_2"}]}],{}, {})
