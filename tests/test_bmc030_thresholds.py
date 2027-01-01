"""Original threshold dividers distinguish approximate and exact ratios."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc030_thresholds import ROOT,reference,deck,LIMIT

class BMC030ThresholdTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc030-thresholds-853.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"01e00477ced4d35e223f7fec5258cedd0b06240d40d7c1c315996d07586cd764")
        r=json.loads(raw)
        self.assertEqual((r["passes"],len(r["rows"])),(42,42))
        self.assertLessEqual(max(q["error_v"]for q in r["rows"]),LIMIT)
        self.assertNotEqual(r["unloaded_square_threshold_v"],r["author_approximate_square_threshold_v"])
        self.assertGreater(r["gate_upper_mutation_error_v"],5.)
        self.assertFalse(r["actual_amplifier_input_current_or_comparator_switching_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
    def test_ground_connection_and_threshold(self):
        self.assertIn("Rsqbottom square 0 1k",deck(12.,0.,1e6))
        self.assertEqual(reference(12.,0.,1e6)[1],0.)
        self.assertLess(reference(12.,1.,1e6)[1],6.)
