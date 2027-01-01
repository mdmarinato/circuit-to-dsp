"""Keep loaded electrical fractions and raw threshold boundary distinct."""
import json
from unittest import TestCase
from scripts.check_bmc070_length_cv import ROOT,ref
class BMC070LengthCVTests(TestCase):
    def test_receipt(self):
        r=json.loads((ROOT/"database/source-revision-audits/bmc070-length-cv-1121.json").read_text())
        self.assertEqual((len(r["rows"]),r["passes"],r["nonpositive_threshold_cases"],r["threshold_ge_rail_cases"]),(90,90,8,2))
        for q in r["rows"]:
            w=ref(q["forced_positive_rail_v"],q["length_fraction_from_ground_end"],q["imposed_external_cv_v"],q["cv_fraction_from_ground_end"])
            self.assertLessEqual(max(abs(a-b)for a,b in zip(w,q["actual_v"])),r["limit_v"])
            self.assertEqual(q["actual_v"][-1]<=0,q["threshold_nonpositive"])
        self.assertFalse(r["actual_pot_taper_headroom_comparator_and_gate_time_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
