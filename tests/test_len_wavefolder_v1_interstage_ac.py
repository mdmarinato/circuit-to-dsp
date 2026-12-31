"""Actual interstage model guard retains all high-frequency phase refusals."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_len_wavefolder_v1_interstage_ac import ROOT,reference,deck

class LenWavefolderV1InterstageTest(TestCase):
    def test_frozen_receipt(self):
        raw=(ROOT/"database/source-revision-audits/len-wavefolder-v1-interstage-587.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"524a6e11100a724b68d78a35cdd0cdb21be6a66d1a2de9cfac8d0c098814d7e7")
        r=json.loads(raw);self.assertEqual((r["observations"],r["passes"]),(72,40))
        self.assertEqual({v["frequency_hz"] for v in r["rows"] if not v["pass"]},{10000,20000,40000,60000})
        self.assertGreater(r["doubled_capacitor_error_V"],.6)
        self.assertFalse(r["actual_BJT_collector_voltage_and_base_loading_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
    def test_original_series_cap_network(self):
        self.assertEqual(reference(None,1000)[0],-12)
        self.assertLess(abs(reference(None,20)[1]),12*68000/95000)
        self.assertIn("Cinter amp postcap 680n",deck("MODEL",None))
        self.assertNotIn("Rload",deck("MODEL",None))
