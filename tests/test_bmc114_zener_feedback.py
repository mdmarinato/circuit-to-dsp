"""Numeric agreement is not the author's ±5.1 V physical claim."""
import json
from unittest import TestCase
from scripts.check_bmc114_zener_feedback import ROOT,ref
class BMC114ZenerFeedbackTests(TestCase):
    def test_receipt(self):
        r=json.loads((ROOT/"database/source-revision-audits/bmc114-zener-feedback-1052.json").read_text())
        self.assertEqual((len(r["rows"]),r["passes"],r["loaded_output_above_nominal_5p1v"]),(44,44,24))
        for q in r["rows"]:
            want=ref(q["imposed_mixer_v"],q["generic_forward_v"],q["generic_pair_series_ohm"],q["imposed_load_ohm"])
            self.assertLessEqual(max(abs(a-b)for a,b in zip(want,q["actual_v"])),r["limit_v"])
            self.assertEqual(q["outside_nominal_author_5p1v"],abs(want[-1])>5.1)
        self.assertFalse(r["actual_1N4733_forward_breakdown_dynamic_law_and_opamp_swing_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
    def test_pair_not_ideal_5p1v_clip(self):
        a=ref(10.,.8,100.,100000.)[-1]
        self.assertLess(a,-5.1)
        self.assertAlmostEqual(a,-ref(-10.,.8,100.,100000.)[-1])
