"""Load-image identity alone is not a source rebuild or firmware execution."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_super_phrsr_firmware_identity import ROOT,payload

class SuperPHRSRFirmwareIdentityTest(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/super-phrsr-firmware-identity-641.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"98cce48e67a21db1ca48bfd22098e0434e97d95604fffb59ee5226d640f71ea7")
        r=json.loads(raw)
        self.assertEqual((r["ELF_file_byte_count"],r["ELF_whole_file_different_byte_positions"],r["load_image_bytes"]),(856592,492260,10856))
        self.assertTrue(r["ELFs_and_original_BIN_load_image_byte_identical"])
        self.assertTrue(r["negative_payload_byte_control_detected"])
        self.assertTrue(r["truncated_ELF_refused"])
        self.assertEqual(r["source_configuration"]["ADC_regular_ranks"],[[1,11,"PB0_DC"],[2,12,"PB1_RATE"]])
        self.assertEqual(r["source_configuration"]["IOC_declared_SYSCLK_Hz"],8000000)
        self.assertEqual(r["source_configuration"]["SystemCoreClock_initial_variable_Hz"],72000000)
        self.assertFalse(r["source_configuration"]["actual_clock_frequency_and_timer_period_qualified"])
        self.assertFalse(r["firmware_executed_or_flashed"])
        self.assertFalse(r["source_to_binary_reproducibility_qualified"])

    def test_malformed_payload(self):
        with self.assertRaises(ValueError):
            payload(b"\x7fELF\x01\x01\x01"+bytes(45))
