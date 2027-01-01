"""Manufacturer pin candidates and unverified firmware/control acquisition."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc042_pic_datasheet import ROOT,PIN_MAP,PDF_SHA,impedance

class BMC042PicDatasheetTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc042-pic-datasheet-877.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"e0e4df929cbaa377331f02d37e6eb9566e18ce82f5504300b060c6ad77cfc840")
        r=json.loads(raw)
        self.assertEqual(r["manufacturer_pdf_sha256"],PDF_SHA)
        self.assertEqual(r["manufacturer_pin_candidates_and_visible_roles"],PIN_MAP)
        self.assertEqual(r["fractions_above_recommended"],5)
        self.assertFalse(r["actual_configuration_registers_or_fosc_verified"])
        self.assertFalse(r["actual_PWM_frequency_or_resolution_verified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
    def test_ideal_pot_impedance(self):
        self.assertEqual(impedance(.5),25000.)
        self.assertEqual(impedance(0.),0.)
        self.assertLess(impedance(.1),10000.)
