"""Final source amplifier's gain/phase refusals remain explicit."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_len_wavefolder_v1_output_ac import ROOT,reference,deck

class LenWavefolderV1OutputTest(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/len-wavefolder-v1-output-588.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"147299edd338a33ff3b2872c6ade77d4f3ba4c8c476769163e404c344e0357c8")
        r=json.loads(raw);self.assertEqual((r["observations"],r["passes"]),(72,40))
        self.assertEqual({v["frequency_hz"] for v in r["rows"] if not v["pass"]},{10000,20000,40000,60000})
        self.assertGreater(r["doubled_capacitor_error_V"],.7)
        self.assertFalse(r["actual_BJT_collector_voltage_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
    def test_exact_output_return(self):
        self.assertEqual(reference(None,1000)[0],-20)
        self.assertLess(abs(reference(10000,20)[1]),abs(reference(None,20)[1]))
        self.assertIn("Rreturn output 0 100k",deck("MODEL",None))
        self.assertIn("Cout postseries output 10u",deck("MODEL",None))
