"""Preserve conditional mixer overloads separately from numeric refusals."""
import json
from unittest import TestCase
from scripts.check_bmc114_mixer_dc import ROOT,reference
class BMC114MixerDCTests(TestCase):
    def test_receipt(self):
        r=json.loads((ROOT/"database/source-revision-audits/bmc114-mixer-dc-1048.json").read_text())
        self.assertEqual((len(r["rows"]),r["passes"],r["nominal_rail_refusals"]),(40,38,10))
        for q in r["rows"]:
            w=reference(q["electrical_fractions_from_pin1"],q["imposed_band_v"])
            err=max(abs(a-b)for a,b in zip(w,q["actual_v"]))
            self.assertEqual(q["numeric_pass"],err<=r["limit_v"])
            self.assertEqual(q["within_nominal_12v_rails"],abs(w[2])<12)
        self.assertLess(r["centered_max_abs_mix_v"],1e-12)
        self.assertFalse(r["actual_diodes_TL074_output_and_pot_taper_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
    def test_common_bus_loading(self):
        f=(0.,.25,.5,.75,1.);x=(1.,2.,3.,4.,5.)
        y=reference(f,x)
        self.assertGreater(y[0],0.)
        self.assertAlmostEqual(y[2],43.47826086956523)
        self.assertNotAlmostEqual(y[2],sum((2*t-1)*v for t,v in zip(f,x)))
