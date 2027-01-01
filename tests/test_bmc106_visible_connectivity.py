"""Guard exact visible roles and unresolved physical assignment."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc106_visible_connectivity import ROOT

class BMC106ConnectivityTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc106-visible-connectivity-980.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"81202dd73a302f367d4acfb89667a7ec6f0b48a5e31e1ce076619d62393efd67")
        r=json.loads(raw)
        self.assertEqual(r["logical_terminal_incidences"],125)
        self.assertEqual(r["resistor_population"],{"10":2,"1000":6,"10000":6,"33000":2,"100000":2})
        self.assertEqual(r["capacitor_population"],{"1e-06":4,"1e-05":2,"1e-08":4})
        for i in (1,2):
            self.assertEqual(r["capacitors"][f"pole1_cap{i}"]["ends"],[f"pole1{i}",f"res_output{i}"])
            self.assertEqual(r["capacitors"][f"pole2_cap{i}"]["ends"],[f"pole2{i}","gnd"])
            for g in (1,2):
                p=r["pot_tracks"][f"SLEW{i}/{g}"]["contacts"]
                self.assertEqual(p["2"],p["3"])
            self.assertEqual(r["opamp_sections"][f"resonance{i}"]["12"],f"res_wiper{i}")
        self.assertEqual(len(r["connector_visible_rows"]["unnumbered_10_position_top_to_bottom"]),10)
        for k,v in r.items():
            if k.endswith("_qualified"):self.assertFalse(v)
