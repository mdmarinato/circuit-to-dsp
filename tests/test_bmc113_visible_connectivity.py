"""All selector, arithmetic and spare roles; no numbered jack assumption."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc113_visible_connectivity import ROOT
class BMC113ConnectivityTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc113-visible-connectivity-1020.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"24da52f09a94a58d81a65e6765383408c5a09e7f1e375f9729b1ff33346eca52")
        r=json.loads(raw)
        self.assertEqual(r["logical_terminal_incidences"],150)
        self.assertEqual(r["resistor_population"],{"10":2,"1000":6,"100000":15,"200000":1})
        self.assertEqual((len(r["diodes"]),len(r["opamp_sections"]),len(r["jack_symbol_roles"])),(6,10,8))
        for side in ("a","b"):
            self.assertEqual(r["diodes"][f"high_{side}"]["cathode"],"high")
            self.assertEqual(r["diodes"][f"low_{side}"]["anode"],"low")
        self.assertEqual(r["resistors"]["abs_direct_feed"]["ohm"],200000)
        self.assertEqual(r["jack_symbol_roles"]["INA"]["switch_symbol"],"gnd")
        self.assertFalse(r["actual_numbered_jacks_package_and_PCB_qualified"])
