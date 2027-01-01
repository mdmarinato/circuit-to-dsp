"""Visible original signal terminals and absent power contacts."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc030_visible_connectivity import ROOT,R,C,P,D,IC,WIRE,verify

class BMC030VisibleConnectivityTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc030-visible-connectivity-850.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"7a219b5ac849536ea074c04e0e4b80bc87f29d68f72a8aeac1738e33c0879bf4")
        r=json.loads(raw)
        self.assertEqual(verify(R,C,P,D,IC,WIRE),76)
        self.assertEqual(r["omitted_BOM_resistors_ohm"],{"10":2})
        self.assertEqual(r["omitted_BOM_capacitors_f"],{"0.0000001":4,"0.00001":2})
        self.assertTrue(r["gain_pot_pin3_visibly_unconnected"])
        self.assertFalse(r["native_PCB_and_actual_jack_contact_verification"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
    def test_omission_and_invented_gain_contact_refused(self):
        with self.assertRaises(ValueError):verify(R[:-1],C,P,D,IC,WIRE)
        p=dict(P);p["GAIN"]={"type":"A1M","pins":{"1":"gain_minus","2":"preamp_out","3":"preamp_out"}}
        with self.assertRaises(ValueError):verify(R,C,p,D,IC,WIRE)
