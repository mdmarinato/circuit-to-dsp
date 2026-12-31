"""Continuous source-level clock oracle retains nominal rather than physical timing."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_super_phrsr_steady_clock import ROOT,oracle

class SuperPHRSRSteadyClockTest(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/super-phrsr-steady-clock-670.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"ab6b636bd3b9381640cd5af0247cb1e89dc276b28c63d58d7e3ffd8466f3ac41")
        r=json.loads(raw)
        self.assertEqual((r["synthetic_ticks"],r["mismatching_ticks"]),(114688,0))
        self.assertEqual([x["step_callbacks"]for x in r["rows"]],[3,32,120,446])
        self.assertFalse(r["firmware_ELF_executed_or_flashed"])
        self.assertFalse(r["hardware_ISR_frequency_and_jitter_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
    def test_one_tick_delay(self):
        inc,falls,rows=oracle(4095,80)
        self.assertEqual((inc,falls[0]),(7315320,37))
        self.assertEqual(rows[37]["delayed_clk"],1)
        self.assertEqual(rows[38]["mock_dac_value"],4095)
