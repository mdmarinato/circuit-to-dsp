"""Bound actual source SPI command and LDAC host traces."""
from hashlib import sha256
import json
from unittest import TestCase
from scripts.check_len_envelope2_spi import ROOT,expected_trace,SCENARIOS,FRESH

class LenEnvelope2SPITests(TestCase):
    def test_exact_original_spi_trace_population(self):
        raw=(ROOT/"database/source-revision-audits/len-envelope2-spi-457.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"e9621bee38344639bb16f32ab99ec22c4226da5628fb84f57d6dec5cc9f5a1ee")
        r=json.loads(raw)
        self.assertEqual([v["scenario"] for v in r["rows"]],list(SCENARIOS)+list(FRESH))
        self.assertEqual(sum(v["frames"] for v in r["rows"]),73286)
        self.assertEqual(sum(v["transfer_words"] for v in r["rows"]),146572)
        self.assertEqual(sum(v["mismatches"] for v in r["rows"]),0)
        self.assertTrue(all(v["swapped_channel_negative_control_different_frames"]>0 for v in r["rows"]))
        self.assertTrue(all(v["bound_execution"]["repeat_exact"] for v in r["rows"]))
        for key in ("AVR_SPI_clock_verified","AVR_interrupt_timing_verified","whole_circuit_DSP_qualified"):
            self.assertFalse(r[key])
        self.assertEqual(r["physical_fidelity"],"not_run")
    def test_words_and_port_order(self):
        self.assertEqual(expected_trace([(0,4095),(4095,0)]),[(1,0x9000,1,0x1fff,4,2),(1,0x9fff,1,0x1000,4,2)])
        for pair in [(-1,0),(0,4096)]:
            with self.assertRaises(ValueError):expected_trace([pair])
