"""Actual full-width phase wrap is observed in both original modes."""
from hashlib import sha256
import json
from unittest import TestCase
from scripts.check_len_digilfo_avr_rollover import ROOT,END

class LenDigiLFOAVRRolloverTest(TestCase):
    def test_exact_extended_receipt(self):
        raw=(ROOT/"database/source-revision-audits/len-digilfo-avr-rollover-571.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"b9b0adeaa398fb5a4e3439c2614b00e80df97b2b8a01fc5619a3727d8e5a34a8")
        r=json.loads(raw);self.assertEqual(r["run_length_cycles"],END)
        self.assertEqual((r["total_exact_SPI_words"],r["total_exact_LED_values"]),(157446,52482))
        self.assertTrue(r["default_CP569_trace_hashes_unchanged"]);self.assertTrue(r["repeated_extended_raw_traces_equal"])
        for x,mode in zip(r["observations"],(0,1)):
            self.assertEqual(x["integer_oracle"]["frames"],26241)
            wrap,=x["actual_full_width_rollover_events"]
            self.assertEqual((wrap["before"],wrap["increment"],wrap["after"],wrap["sine"]),(4294940584,183969,157257,mode))
            self.assertEqual((wrap["before"]+wrap["increment"])&0xffffffff,wrap["after"])
            self.assertLess(max(x["ISR_duration_cycles_min_max"]),800)
        self.assertFalse(r["physical_DAC_output_verified"]);self.assertFalse(r["whole_circuit_DSP_qualified"])
