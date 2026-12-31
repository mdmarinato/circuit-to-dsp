"""Independent integer oracle controls distinguish original phase and word order."""
from hashlib import sha256
import json
from unittest import TestCase
from scripts.check_len_digilfo_avr_words import ROOT,waves,words,increment_for_cv

class LenDigiLFOAVRWordsTest(TestCase):
    def test_exact_receipt(self):
        raw=(ROOT/"database/source-revision-audits/len-digilfo-avr-words-570.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"ecf398978b537275e7b06d5c13ed07d971d231057b19270872c916fdc15e15fa")
        r=json.loads(raw);self.assertEqual((r["total_exact_SPI_words"],r["total_exact_LED_values"]),(22419,7473))
        self.assertEqual((r["CV0_increment"],r["CV1227_increment"]),(49,183969))
        self.assertEqual(r["independent_table_bin_offsets"],[0,170,341])
        self.assertEqual(r["max_CV_lookahead_indices"],[613,614])
        self.assertEqual(sum(x["lower_24_bit_phase_wraps"]for x in r["observations"]),52)
        self.assertEqual(sum(x["sine_bin_511_frames"]for x in r["observations"]),6)
        self.assertEqual(r["wrong_frequency_sentinel_increment_difference"],92576)
        self.assertTrue(r["actual_phase_continuity_and_before_render_verified"])
        self.assertFalse(r["actual_physical_DAC_output_qualified"])
    def test_synthetic_table_oracle_edges(self):
        table=list(range(512))+[0]
        self.assertEqual(waves((511<<15)|(7<<12),1,table)[0],63)
        self.assertEqual(waves(0,0,table),(0,0,0))
        self.assertEqual(waves(0x800000,0,table),(32768,65535,65535))
        self.assertEqual(words((0,65535,32768)),(0x1000,0x9fff,0x1800))
        with self.assertRaises(ValueError):increment_for_cv(1228,[15]*615)
