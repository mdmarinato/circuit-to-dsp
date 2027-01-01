"""Guard original raw diode routing and all six output dividers."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc107_visible_connectivity import ROOT
class BMC107ConnectivityTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc107-visible-connectivity-990.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"ba3f93546e5b1cdd1ca9935dbd4647f342f948a4f23894d81bff86f3c842046c")
        r=json.loads(raw)
        self.assertEqual(r["logical_terminal_incidences"],175)
        self.assertEqual(r["resistor_population"],{"10":2,"2200":6,"2700":6,"10000":6,"100000":14})
        self.assertEqual((len(r["diodes"]),len(r["LEDs"]),len(r["opamp_sections"])),(14,4,6))
        for i in (1,2):
            self.assertEqual(r["diodes"][f"both_gate{i}"],{"anode":"both_pos","cathode":f"raw{i}"})
            self.assertEqual(r["diodes"][f"none_gate{i}"],{"anode":f"raw{i}","cathode":"none_neg"})
            self.assertEqual(r["diodes"][f"only{i}_off"]["anode"],f"raw{3-i}")
        self.assertTrue(r["logic_uses_raw_pre_output_divider"])
        self.assertFalse(r["actual_numbered_jack_and_device_identity_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
