"""GPIO and MCLR have distinct voltage/configuration conditions."""
import json
from unittest import TestCase
from scripts.check_bmc116_pic_candidate import ROOT,SHA,PINS
class BMC116PICCandidateTests(TestCase):
    def test_receipt(self):
        r=json.loads((ROOT/"database/source-revision-audits/bmc116-pic-candidate-1082.json").read_text())
        self.assertEqual(r["candidate_pdf_sha256"],SHA)
        self.assertEqual(r["candidate_pins"],{str(k):v for k,v in PINS.items()})
        self.assertEqual((r["gate_GPIO_high_min_v_at_VDD_5"],r["gate_MCLR_high_min_v_at_VDD_5"]),(2,4))
        self.assertTrue(r["MCLRE_0_required_for_GPIO_mode"])
        self.assertTrue(r["no_drop_upper_below_MCLR_high"])
        self.assertFalse(r["actual_config_word_oscillator_ADC_RNG_and_weak_pullups_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
