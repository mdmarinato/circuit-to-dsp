"""Original ADC passive network and required valid excitation."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_super_phrsr_adc_panel import ROOT,reference,deck
from scripts.spice_decks import ac_deck

class SuperPHRSRADCPanelTest(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/super-phrsr-adc-panel-644.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"d399c62a5a8e733f99412f1fe632b894b5a76f42bb445ac88f8f8e85927940f7")
        r=json.loads(raw)
        self.assertEqual((r["cases"],r["passes"]),(360,360))
        self.assertTrue(r["bad_stimulus_detected"])
        self.assertGreater(r["wrong_10nF_error_V_per_V"],r["limit"])
        self.assertFalse(r["actual_ADC_switching_sample_capacitance_and_aperture_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])

    def test_excitation_and_center(self):
        self.assertIn("Vdrive ref 0 AC 1",ac_deck(deck(10000,.5,None)))
        self.assertAlmostEqual(abs(reference(10000,.5,None,636.6197723675814)),.5/2**.5)
