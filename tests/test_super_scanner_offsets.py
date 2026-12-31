"""Original ladder and conditional follower output load boundaries."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_super_scanner_offsets import ROOT,reference,deck

class SuperScannerOffsetsTest(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/super-scanner-offsets-596.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"cb9cc3c3d8ab23c3616e2485fe864f634e79a239f85ae1d0a9d2afef61c891b9")
        r=json.loads(raw);self.assertEqual((r["cases"],r["passes"],r["observations"]),(18,18,144))
        self.assertGreater(r["wrong_ladder_resistor_error_V"],.66)
        self.assertTrue(r["top_NEXT_no_neighbor_LAST_load"])
        self.assertFalse(r["actual_LM4040_supply_TL074PW_grade_and_D7_current_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
    def test_exact_offsets(self):
        self.assertEqual(reference(5),(4,3,2,1,4,3,2,1))
        lines=deck("MODEL",5,0,0)
        self.assertNotIn("Rlast1 next1 last 20k",lines)
        self.assertIn("Rlast2 next2 last 20k",lines)
