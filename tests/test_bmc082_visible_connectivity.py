"""Full visible four-channel inventory with unresolved numbered pins."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc082_visible_connectivity import ROOT
class BMC082ConnectivityTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc082-visible-connectivity-971.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"535836c9044e8ecadb5f14bc3e7fa2b2c6445169015ef3c1b80a74bef09f50ce")
        r=json.loads(raw)
        self.assertEqual(r["logical_terminal_incidences"],158)
        self.assertEqual(r["resistor_population"],{"10":2,"1000":4,"100000":12,"200000":4,"330000":4})
        self.assertEqual(r["capacitor_population_drawing"],{"1e-05":10,"1e-08":4})
        self.assertEqual((len(r["diode_symbol_roles"]),len(r["opamp_section_roles"]),len(r["jack_symbol_roles"])),(8,8,8))
        self.assertEqual([r["jack_symbol_roles"][f"IN{i}"]["normal"]for i in range(1,5)],[None,"OUT1","OUT2","OUT3"])
        self.assertFalse(r["actual_numbered_jack_pin_mapping_qualified"])
        self.assertFalse(r["actual_opamp_package_assignment_qualified"])
        self.assertFalse(r["actual_coupling_polarity_bias_and_diode_population_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
