"""Check literal roles and preserve source discrepancies."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc059_visible_connectivity import ROOT
class BMC059ConnectivityTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc059-visible-connectivity-950.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"f1bbbac730917420d27f23fade6a932de7d94ed901c89f208e25596a4d01bca7")
        r=json.loads(raw)
        self.assertEqual(r["logical_terminal_incidences"],167)
        self.assertEqual(r["resistor_population"],{"10":2,"1000":5,"47000":3,"68000":2,"100000":13,"200000":2,"470000":4,"750000":7})
        self.assertEqual(r["output_comparator_groups"],{"3MX":[0,6],"5MX":[0,2,4,6],"8MX":list(range(7))})
        self.assertEqual(len(r["opamp_section_roles"]),12)
        self.assertEqual(r["pot_roles"]["PWMHI"]["1"],"hi_manual_end")
        self.assertEqual(r["pot_roles"]["PWMLO"]["3"],"lo_manual_end")
        self.assertEqual(sum(c[1]is None for c in r["capacitors_unmarked_bypass_value"]),6)
        self.assertFalse(r["actual_package_assignment_and_bypass_value_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
