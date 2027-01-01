"""Candidate manufacturer's pin numbers never infer the actual board connections."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_super_chorus_mcu_pins import ROOT,PINS,DOC_SHA
class SuperChorusMCUPinsTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/super-chorus-mcu-pins-815.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"512a300f1c6da2ea1809400f8174299976a645842a0490e96e8c83d66a9a587e")
        r=json.loads(raw)
        self.assertEqual(r["official_datasheet_sha256"],DOC_SHA)
        self.assertEqual({x["pin_name"]:(x["manufacturer_UFQFPN32_pin"],x["IOC_signal"],x["manufacturer_capability_crosscheck"])for x in r["rows"]},PINS)
        self.assertTrue(r["DAC1_OUT1_audio_updated_in_reviewed_TIM2_ISR"])
        self.assertTrue(r["DAC1_OUT2_initial_2047_in_source"])
        self.assertTrue(r["DAC1_OUT2_physical_function_unknown"])
        self.assertFalse(r["native_DipTrace_pad_to_net_mapping_qualified"])
