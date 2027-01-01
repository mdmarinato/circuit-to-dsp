"""Original drawn populations and explicit package-role boundaries."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc109_visible_connectivity import ROOT
class BMC109ConnectivityTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc109-visible-connectivity-1004.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"fdd6c7f5a48e97f491ee238f82448f98f864dea79c7476bbe29e4ac155d97a7b")
        r=json.loads(raw)
        self.assertEqual(r["logical_terminal_incidences"],173)
        self.assertEqual(r["resistor_population"],{"10":2,"470":2,"1000":2,"10000":8,"22000":4,"82000":2,"100000":8,"120000":2,"220000":6})
        self.assertEqual((len(r["transistors"]),len(r["capacitors"]),len(r["opamp_sections"]),len(r["LEDs"])),(4,10,6,4))
        for i in (1,2):
            self.assertEqual(r["transistors"][f"transistor_a{i}"]["roles"]["emitter"],r["transistors"][f"transistor_b{i}"]["roles"]["emitter"])
            self.assertEqual(r["capacitors"][f"coupling_a{i}"]["ends"],[f"collector_a{i}",f"coupled_a{i}"])
            self.assertEqual(r["resistors"][f"out_feedback{i}"]["ohm"],220000)
        self.assertIsNone(r["BOM_transistor_population"])
        self.assertFalse(r["actual_fitted_transistor_pin_assignment_and_jacks_qualified"])
