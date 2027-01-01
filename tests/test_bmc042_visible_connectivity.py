"""Original BMC042 bus and visible MCU roles, capacitor count retained."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc042_visible_connectivity import ROOT,R,C,P,BUS,IC,D,HEADER,verify

class BMC042VisibleConnectivityTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc042-visible-connectivity-870.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"f92bf03d5ac5ed2211aaa7f457adef22eb695de079c00f5ea46c0d8991a18a54")
        r=json.loads(raw)
        self.assertEqual(verify(R,C,P,BUS,IC,D,HEADER),68)
        self.assertEqual(r["100k_bussed_array_pins"],{"1":"gnd","2":"in","3":"Loop","4":"Time","5":"conditioned"})
        self.assertEqual((r["schematic_0_01uF_count"],r["BOM_0_01uF_count"]),(5,3))
        self.assertTrue(r["installed_count_unknown"])
        self.assertFalse(r["native_PCB_continuity_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
    def test_mutated_bus_and_capacitor_refused(self):
        b=dict(BUS);b["3"],b["4"]=b["4"],b["3"]
        with self.assertRaises(ValueError):verify(R,C,P,b,IC,D,HEADER)
        with self.assertRaises(ValueError):verify(R,C[:-1],P,BUS,IC,D,HEADER)
