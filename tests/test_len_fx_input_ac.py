"""Original input and dry stage forced-load response with explicit refusals."""
from hashlib import sha256
import json
from collections import Counter
from unittest import TestCase
from scripts.check_len_fx_input_ac import ROOT,reference,deck

class LenFXInputACTest(TestCase):
    def test_exact_receipt(self):
        raw=(ROOT/"database/source-revision-audits/len-fx-input-ac-557.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"6ce305fb355a0d22cf7edcaf5f8390d2ea7a7afa5583c61c6e77a87dcc7ec984")
        r=json.loads(raw);self.assertEqual((r["observations"],r["passes"]),(243,234))
        self.assertEqual(r["original_attempt"],"original_execution_refused")
        self.assertEqual(Counter((x["node"],x["frequency_hz"])for x in r["rows"]if not x["pass"]),{("dry",60000):9})
        self.assertFalse(r["actual_ABE_input_impedance_bias_qualified"]);self.assertFalse(r["actual_mix_pot_load_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
    def test_independent_loading_and_original_input_source(self):
        self.assertEqual(reference(10000,100000,0),(-.2,0j,0j))
        self.assertNotEqual(reference(10000,100000,20)[1],reference(100000,100000,20)[1])
        self.assertEqual(reference(10000,100000,20)[2],reference(100000,100000,20)[2])
        self.assertIn("Vdrive drive 0 AC 1",deck("MODEL",10000,100000))
