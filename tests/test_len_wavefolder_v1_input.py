"""Conditional v1 original attenuator loading and exact preamp, not folding model."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_len_wavefolder_v1_input import ROOT,reference,deck

class LenWavefolderV1InputTest(TestCase):
    def test_actual_receipt(self):
        raw=(ROOT/"database/source-revision-audits/len-wavefolder-v1-input-585.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"912afc651506c30895df2531dd3e5bf6d4e79ff2e08f5b8d430ed4ce543c590d")
        r=json.loads(raw);self.assertEqual((r["observations"],r["passes"]),(270,270))
        self.assertEqual(sum(x["zero_target"]for x in r["rows"]),54)
        self.assertAlmostEqual(r["ideal_input_max_wiper_gain"],100/599)
        self.assertFalse(r["actual_BJT_base_loading_qualified"]);self.assertFalse(r["actual_header_mating_and_pot_angle_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
    def test_original_loaded_fraction(self):
        self.assertEqual(reference(0,100000,1000),(0,0))
        self.assertAlmostEqual(reference(1,100000,1000)[1],1.18*100/599)
        self.assertIn("Vshortbottom wiper 0 0",deck("MODEL",0,10000))
        self.assertIn("Vshorttop high wiper 0",deck("MODEL",1,10000))
