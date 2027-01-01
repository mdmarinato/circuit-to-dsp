"""Both ladder topologies tested without choosing the actual PCB mapping."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc059_threshold_loading import ROOT,TOPOLOGIES,ENDPOINTS,CURRENTS
class BMC059LadderLoadingTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc059-threshold-loading-954.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"0a3a024e27d26506412067ec353d9952b7225b7eae3b3fdd363af279b4be5a60")
        r=json.loads(raw)
        self.assertEqual((r["passes"],len(r["rows"])),(30,30))
        self.assertEqual(len({(q["topology"],tuple(q["forced_endpoint_v"]),tuple(q["imposed_input_currents_a"]))for q in r["rows"]}),len(TOPOLOGIES)*len(ENDPOINTS)*len(CURRENTS))
        self.assertIsNone(r["actual_ladder_contact_mapping"])
        self.assertTrue(r["currents_not_manufacturer_specifications"])
        self.assertFalse(r["actual_comparator_input_current_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
