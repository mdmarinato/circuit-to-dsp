"""Keep the original crystal rate and candidate ADC settings distinct."""
import json
from unittest import TestCase
from scripts.check_bmc117_pic_clock import ROOT,SHA,DIVIDERS
class BMC117PicClockTests(TestCase):
    def test_receipt(self):
        r=json.loads((ROOT/"database/source-revision-audits/bmc117-pic-clock-1104.json").read_text())
        self.assertEqual(r["candidate_pdf_sha256"],SHA)
        self.assertEqual(r["candidate_supply_at_20MHz_v"],[4.5,5.5])
        self.assertEqual(r["instruction_cycle_us"],.2)
        self.assertEqual({q["divider"]:q["ADCS_bits"]for q in r["clock_rows"]},DIVIDERS)
        self.assertEqual([q["divider"]for q in r["clock_rows"]if q["admissible_if_VREF_ge_3V"]],[32,64])
        self.assertEqual([q["divider"]for q in r["clock_rows"]if q["admissible_full_VREF_range"]],[64])
        self.assertEqual(next(q["TAD_us"]for q in r["clock_rows"]if q["divider"]==32),1.6)
        self.assertFalse(r["FRC_awake_recommended_above_1MHz"])
        self.assertFalse(r["actual_OSC_mode_ADCS_bits_timers_ADC_acquisition_program_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
