"""Reject an unloaded pot approximation and explicit raw-voltage overclaims."""
import json
from unittest import TestCase
from scripts.check_bmc117_pitch_control import ROOT,reference,kcl
class BMC117PitchControlTests(TestCase):
    def test_receipt(self):
        r=json.loads((ROOT/"database/source-revision-audits/bmc117-pitch-control-1101.json").read_text())
        self.assertEqual((len(r["rows"]),r["passes"],r["above_5v"],r["below_0v"]),(144,144,33,31))
        for q in r["rows"]:
            args=(q["fractions"],q["control_top_v"],q["one_volt_input_v"],q["trim_ohm"])
            a,v=reference(*args);actual,g=kcl(*args)
            self.assertLessEqual(abs(v-q["actual_raw_v"]),r["limit"])
            self.assertLessEqual(abs(g-v),r["limit"])
            self.assertLessEqual(max(abs(x-y) for x,y in zip(a,actual)),r["limit"])
            self.assertEqual(q["raw_above_nominal_ADC_5v"],g>5)
            self.assertEqual(q["raw_below_0v"],g<0)
        self.assertFalse(r["actual_pot_taper_clamps_ADC_firmware_pitch_law_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
    def test_unloaded_mutation(self):
        _,v=reference((.5,0.,0.),(5.,5.,0.),0.,0.)
        self.assertAlmostEqual(v,2.0)
        self.assertGreater(abs(v-2.5),.49)
