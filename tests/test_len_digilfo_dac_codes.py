"""Primary nominal DAC equation, exact emulated words and command guards."""
from hashlib import sha256
import json
from unittest import TestCase
from scripts.check_len_digilfo_dac_codes import ROOT,decode,PDFS

class LenDigiLFODACCodesTest(TestCase):
    def test_exact_receipt(self):
        raw=(ROOT/"database/source-revision-audits/len-digilfo-dac-codes-574.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"f3a45afa2bab564873353874dac6f5b58cac99cb6bb9fef3aa32a82a4b5d91c4")
        r=json.loads(raw);self.assertEqual(r["nominal_voltage_comparisons"],22419)
        self.assertEqual(r["source_lane_pin_identities"],["U3.8","U3.6","U4.8"])
        for name,(_,digest)in PDFS.items():self.assertEqual(r["primary_DAC_datasheets"][name]["sha256"],digest)
        self.assertEqual(r["observations"][2]["lane_min_max_nominal_mV"],[[0,4095]]*3)
        self.assertTrue(all(x["refused"]for x in r["negative_command_controls"]))
        self.assertFalse(r["actual_DAC_offset_INL_and_settling_qualified"]);self.assertFalse(r["actual_supply_and_analog_output_qualified"])
    def test_decode_original_command_and_guard(self):
        self.assertEqual(decode(0x1000,1),(0,0));self.assertEqual(decode(0x9fff,2),(4095,4095))
        self.assertEqual(decode(0x1800,3),(2048,2048))
        for x,y in ((0x3000,1),(0x0000,1),(0x9000,1),(0x1000,2)):
            with self.assertRaises(ValueError):decode(x,y)
