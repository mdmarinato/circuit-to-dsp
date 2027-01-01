"""Dynamic clamp receipt preserves stress boundary without firmware inference."""
import json
from unittest import TestCase
from scripts.check_bmc116_adc_transient import ROOT,reference,stimulus
class BMC116ADCTransientTests(TestCase):
    def test_receipt(self):
        r=json.loads((ROOT/"database/source-revision-audits/bmc116-adc-transient-1086.json").read_text())
        self.assertEqual((len(r["rows"]),r["passes"],r["frames_per_case"]),(8,8,512))
        self.assertEqual(sum(q["abs_rating_refusal_samples"]for q in r["rows"]),474)
        self.assertTrue(all(q["max_error_v"]<=r["limit_v"]for q in r["rows"]))
        self.assertFalse(r["actual_PIC_sample_schedule_input_protection_and_fitted_clamp_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
    def test_source_rc_charge(self):
        y=reference(stimulus(3.,32)[:40],.2,20.)
        self.assertEqual(y[0],0.)
        self.assertGreater(y[20],2.9)
