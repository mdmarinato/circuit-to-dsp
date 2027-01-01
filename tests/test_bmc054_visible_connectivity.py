"""Partial visible BMC054 inventory deliberately refuses assumed mirrored HVOL."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc054_visible_connectivity import ROOT,R,C,POTS,IC1,IC2,X1,J1,PADS,verify

class BMC054VisibleConnectivityTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc054-visible-connectivity-910.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"9d9b539d105b405cd6ae79b5559159e12790dc19aaf81629f8e6969394e71e88")
        r=json.loads(raw)
        self.assertEqual((r["logical_terminal_incidences"],r["assigned_logical_terminal_incidences"]),(167,165))
        self.assertEqual(r["resistor_population"],{"100000":18,"1000":4,"10":4})
        self.assertEqual(r["unresolved_pot_contacts"],["HVOL/2.1","HVOL/2.3"])
        self.assertEqual(verify(R,C,POTS,IC1,IC2,X1,J1,PADS),167)
        mutant={k:dict(v)for k,v in POTS.items()};mutant["HVOL/2"].update({"1":"gnd","3":"hvolR_feed"})
        with self.assertRaises(ValueError):verify(R,C,mutant,IC1,IC2,X1,J1,PADS)
        self.assertFalse(r["right_HVOL_feed_mapping_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
