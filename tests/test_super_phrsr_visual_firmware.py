"""Preserve printed pins and source-level IO role disagreements."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_super_phrsr_visual_firmware import ROOT,uncomment

class SuperPHRSRVisualFirmwareTest(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/super-phrsr-visual-firmware-640.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"ee34fb0456bb0a8bc8955fe5e318134562b6d049877fc51b2ad0f55662094f98")
        r=json.loads(raw)
        self.assertEqual(len(r["visible_MCU_signal_pins"]),10)
        self.assertEqual(r["firmware_button_to_schematic_switch"],{"left":"S3","right":"S1","steps":"S2"})
        self.assertEqual(r["firmware_sequence_to_visible_output"],{"seq_a":["DAC1_CH2","BOUT"],"seq_b":["DAC1_CH1","AOUT"]})
        self.assertEqual(r["firmware_detected_CLK_IN_transition"],"GPIO falling 1 to 0")
        self.assertEqual((r["visible_LED_PDF_orderable"],r["LED_BOM_orderable"]),("VAOL-3MAE2","VAOL-3LAE2"))
        self.assertIsNone(r["installed_LED_orderable"])
        self.assertEqual(len(r["negative_controls"]),3)
        self.assertFalse(r["actual_ADC_sequence_config_qualified"])
        self.assertFalse(r["physical_panel_switch_orientation_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])

    def test_ignore_inactive_comments(self):
        self.assertEqual(uncomment("x; // wrong\n/* wrong */ y;"),"x; \n y;")
