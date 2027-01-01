"""Adjacent-only recovery retains original graph, segment and rail refusals."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc082_adjacent_segment import ROOT
class BMC082AdjacentTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc082-adjacent-segment-977.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"71a4c221a86fb2dedc0b4ba559d7d484f03c802e2ea070b431d99c247f1723df")
        r=json.loads(raw)
        self.assertEqual((r["recovered"],len(r["rows"]),r["original_segment_refusals_retained"],r["original_graph_domain_refusals_retained"],r["original_rail_refusals_retained"]),(4,4,4,6,1))
        self.assertTrue(all(abs(q["adjacent_segment"]-q["original_segment"])==1 and q["within_graph_segment"] for q in r["rows"]))
        self.assertFalse(r["actual_diode_switching_and_device_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
