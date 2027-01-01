"""Check visible inventory while preserving unshown functions."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc050_visible_connectivity import ROOT
class BMC050ConnectivityTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc050-visible-connectivity-940.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"71f58ae2a86594be794109cd6c879dfddece0a1ca322cdd894d32dbb9bb10c36")
        r=json.loads(raw)
        self.assertEqual(r["drawing_logical_terminal_incidences"],87)
        self.assertEqual(r["resistor_population"],{"10":2,"1000":6,"100000":2})
        self.assertEqual(r["capacitor_population"],{"2.2e-07":1,"1e-08":4,"1e-05":2})
        self.assertEqual(r["CD4066_numbered_roles_drawing"]["8"],"direct_buf")
        self.assertEqual(r["prose_sample_tap_alternative"],"D")
        self.assertEqual(r["CD4066_unshown_pins"],[1,2,10,11,12,13])
        self.assertIsNone(r["actual_board_sample_tap"])
        self.assertFalse(r["actual_board_pin_mapping_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
