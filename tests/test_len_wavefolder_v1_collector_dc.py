"""Source collector current is imposed, never inferred from a generic BJT."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_len_wavefolder_v1_collector_dc import ROOT,reference,deck

class LenWavefolderV1CollectorTest(TestCase):
    def test_receipt_and_refusals(self):
        raw=(ROOT/"database/source-revision-audits/len-wavefolder-v1-collector-dc-586.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"f8d7ca02103af98fb478841a32088fb0ba84e1a3aae3921b076cfdf3e418a8c5")
        r=json.loads(raw)
        self.assertEqual((r["cases"],r["passes"]),(14,12))
        refused=[x for x in r["rows"] if not x["pass"]]
        self.assertEqual([(x["stage"],x["forced_collector_current_A"]) for x in refused],[("second",-60e-6),("second",60e-6)])
        self.assertTrue(all(x["requested_ideal_output_exceeds_linear_interval"] for x in refused))
        self.assertGreater(r["wrong_feedback_resistor_max_difference_V"],2)
        self.assertFalse(r["actual_BJT_base_emitter_collector_behavior_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
    def test_exact_resistor_ratios(self):
        self.assertAlmostEqual(reference("first",20e-6)[2],-2.4)
        self.assertAlmostEqual(reference("second",20e-6)[2],-4)
        self.assertIn("Rfeedback amp minus 120000",deck("MODEL","first",0))
        self.assertIn("Rfeedback amp minus 200000",deck("MODEL","second",0))
