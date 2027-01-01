"""Electrical input fractions are not guessed logarithmic shaft positions."""
import json
from unittest import TestCase
from scripts.check_bmc114_input_loading import ROOT,ref
class BMC114InputLoadingTests(TestCase):
    def test_receipt(self):
        r=json.loads((ROOT/"database/source-revision-audits/bmc114-input-loading-1057.json").read_text())
        self.assertEqual((len(r["rows"]),r["passes"]),(60,60))
        for q in r["rows"]:
            w=ref(q["imposed_input_v"],q["input_electrical_fraction"],q["imposed_source_ohm"],q["imposed_buffer_input_ohm"])
            self.assertLessEqual(max(abs(a-b)for a,b in zip(w,q["actual_v"])),r["limit_v"])
        self.assertLess(ref(5.,.5,10000.,1000000.)[-1],2.5)
        self.assertFalse(r["actual_A_taper_shaft_curve_and_TL074_input_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
