"""Reject independent-pots mute mutant using source shared-bus basis drives."""
import json
from unittest import TestCase
from scripts.check_bmc114_centered_leakage import ROOT,analytic
class BMC114CenteredLeakageTests(TestCase):
    def test_receipt(self):
        r=json.loads((ROOT/"database/source-revision-audits/bmc114-centered-leakage-1060.json").read_text())
        self.assertEqual((len(r["rows"]),r["passes"],r["independent_mute_mutant_refusals"]),(90,90,80))
        for q in r["rows"]:
            w=analytic(q["off_center_track_index"],q["off_center_electrical_fraction"],q["driven_centered_track_index"],q["imposed_band_v"])
            self.assertLessEqual(max(abs(a-b)for a,b in zip(w,q["actual_v"])),r["limit_v"])
            self.assertEqual(q["independent_mute_mutant_rejected"],q["off_center_track_index"]is not None)
            self.assertTrue(q["inactive_generic_zener"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
    def test_explicit_holdout_and_null(self):
        a=analytic(0,1.,1,1.)
        self.assertAlmostEqual(a[0],.08547008547008547)
        self.assertAlmostEqual(a[2],-.8547008547008547)
        self.assertAlmostEqual(a[3],1.0154861640010155)
        self.assertEqual(analytic(None,None,1,1.)[-1],0.)
