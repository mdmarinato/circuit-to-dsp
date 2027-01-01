"""Raw control voltage is not the actual clamped ADC voltage."""
import json
from unittest import TestCase
from scripts.check_bmc116_cv_control import ROOT,ref
class BMC116CVControlTests(TestCase):
    def test_receipt(self):
        r=json.loads((ROOT/"database/source-revision-audits/bmc116-cv-control-1084.json").read_text())
        self.assertEqual((len(r["rows"]),r["passes"],r["above_5v_count"],r["below_zero_count"],r["amp_rail_refusals"]),(120,120,34,24,1))
        for q in r["rows"]:
            w=ref(q["forced_rail_v"],q["both_source_220k_variant_ohm"],q["main_electrical_fraction"],q["mod_electrical_fraction"],q["forced_cv_v"])
            self.assertLessEqual(max(abs(a-b)for a,b in zip(w,q["actual_v"])),r["limit_v"])
        self.assertFalse(r["actual_TL074_clamps_ADC_sampling_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
