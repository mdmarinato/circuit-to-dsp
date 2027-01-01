"""Four channels and two line busses without inferred headphone network."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc054_line_mix import ROOT,PROBES

class BMC054LineMixTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc054-line-mix-913.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"b6e65f1e0c6fdd33fe1027c97e37d3862ca35faf8bf4bf71a2c84bee906ab5d1")
        r=json.loads(raw)
        self.assertEqual((len(r["rows"]),r["passes"],r["observation_count"]),(60,60,600))
        self.assertEqual(len(PROBES),10)
        self.assertGreater(r["wrong_same_direction_error_v"],4.7)
        self.assertTrue(r["external_bus_pads_imposed_unconnected"])
        self.assertFalse(r["right_HVOL_and_physical_TL074_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
