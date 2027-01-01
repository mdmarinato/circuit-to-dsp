"""Two ADC paths remain separate; stress and raw-rail refusals stay visible."""
import json
from unittest import TestCase
from scripts.check_bmc116_joined_cv import ROOT,reference
class BMC116JoinedCVTests(TestCase):
    def test_receipt(self):
        r=json.loads((ROOT/"database/source-revision-audits/bmc116-joined-cv-1096.json").read_text())
        self.assertEqual((len(r["rows"]),r["passes"],r["nominal_adc_refusals"],r["abs_voltage_refusals"],r["raw_amp_rail_refusals"]),(24,24,24,18,2))
        for q in r["rows"]:
            w=reference(q["forced_rail_v"],q["variant_r_ohm"],q["repeat_and_frequency_control_values"],q["generic_forward_v"],q["generic_resistance_ohm"])
            self.assertLessEqual(max(abs(a-b)for a,b in zip(w,q["actual_v"])),r["limit_v"])
        self.assertFalse(r["actual_rail_loading_fitted_clamps_ADC_acquisition_and_firmware_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
