"""Conditional fixed-gm equation solver is explicitly not a chip model."""
from hashlib import sha256
import json
from unittest import TestCase
from scripts.check_len_vcf4p_ideal_gm import ROOT,GMS,FREQS,reference


class LenVCF4PIdealGMTests(TestCase):
    def test_conditional_equation_receipt(self):
        raw=(ROOT/"database/source-revision-audits/len-vcf4p-ideal-gm-529.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"d236807348e08d088fd100ccb0fb4e356ba6efcaab2031cb6fc7d59a0e476825")
        r=json.loads(raw)
        self.assertEqual(r["gm_values_S"],list(GMS))
        self.assertEqual({v["frequency_hz"]for v in r["rows"]},set(FREQS))
        self.assertEqual((r["observations"],r["passes"]),(120,120))
        self.assertLess(max(v["absolute_complex_error"]for v in r["rows"]),1e-8)
        self.assertGreater(r["wrong_second_cell_capacitor_negative_max_difference"],.02)
        self.assertTrue(r["fixed_gm_not_actual_device_measurement"])
        self.assertTrue(r["Q_VCA_output_forced_zero"])
        self.assertFalse(r["actual_SSI2140_model"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
    def test_independent_four_cell_falloff(self):
        self.assertLess(abs(reference(GMS[1],60000)[-1]),abs(reference(GMS[1],20)[-1]))
