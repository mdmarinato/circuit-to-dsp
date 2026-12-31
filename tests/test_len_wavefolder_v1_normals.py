"""Documentary jack switch conditions, never actual mating evidence."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_len_wavefolder_v1_normals import ROOT,reference,deck

class LenWavefolderV1NormalsTest(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/len-wavefolder-v1-normals-589.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"199f890de2275fc4dc367d45730379dc4031d048e3259d6c1c4ed16f24f64b0a")
        r=json.loads(raw);self.assertEqual((r["observations"],r["passes"]),(432,432))
        zeros=[v for v in r["rows"] if v["zero_target"]]
        self.assertEqual(len(zeros),270);self.assertTrue(all(v["absolute_error_V"]==0 for v in zeros))
        self.assertGreater(r["wrong_normal_error_V"],.09)
        self.assertFalse(r["physical_switch_and_header_mating_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
    def test_independent_normal_selection(self):
        self.assertEqual(reference(1,"normal","out1",1000),(0,0,0))
        self.assertEqual(reference(2,"plug","out1",1000),(0,0,0))
        self.assertGreater(reference(2,"normal","out1",1000)[2],.09)
        self.assertIn("Vselected tip out1 0",deck("MODEL",2,"normal","out1",1000))
