"""Author-described alternate keeps identity and stock route distinct."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc054_eight_input_line import ROOT,alternate,PAIRS,DRIVES,LOADS

class BMC054EightInputTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc054-eight-input-line-923.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"8423205b9b4d12cc7c8bcf65e474a962c62dc3a00e6990e0817d380bd052d358")
        r=json.loads(raw)
        self.assertEqual((len(r["rows"]),r["passes"],r["observation_count"]),(36,36,504))
        self.assertGreater(r["wrong_second_right_bus_error_v"],.25)
        self.assertTrue(r["stock_four_input_reference_distinct"])
        self.assertFalse(r["actual_two_board_power_ground_and_copper_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
        lines=alternate(PAIRS[0],DRIVES[1],LOADS[0])
        self.assertEqual(sum(x.startswith("RBmix")for x in lines),8)
        self.assertEqual(sum(x.startswith("RfbL")for x in lines),1)
        self.assertFalse(any(x.startswith("RBfbL")for x in lines))
