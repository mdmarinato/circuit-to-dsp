"""Static compiled clock evidence; no real IRQ timing or firmware execution."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_super_phrsr_static_timer import ROOT,nominal_clock

class SuperPHRSRStaticTimerTest(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/super-phrsr-static-timer-669.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"24959a1cc6844e7c9864f4a18b19d67698361fb273c7740ececdcb3650cb41cc")
        r=json.loads(raw)
        self.assertEqual(r["matched_instruction_rows"],51)
        self.assertTrue(r["instruction_tamper_refused"])
        self.assertTrue(r["compiled_register_writes_include_EGR_update"])
        self.assertEqual(r["nominal_clock"]["nominal_update_rate_fraction_Hz"],[64000000,45001])
        self.assertFalse(r["actual_initial_interrupt_and_steady_hardware_ISR_cadence_qualified"])
        self.assertFalse(r["firmware_ELF_executed_or_flashed"])
    def test_inclusive_counter_and_CKD(self):
        a=nominal_clock()
        self.assertEqual(a["nominal_TIM3_input_Hz"],64000000)
        self.assertEqual(a["nominal_steady_period_us"],703.140625)
        self.assertAlmostEqual(nominal_clock(incorrect_ckd_counter=True)["nominal_update_rate_Hz"],a["nominal_update_rate_Hz"]/4)
        self.assertNotEqual(nominal_clock(incorrect_arr=True)["nominal_update_rate_Hz"],a["nominal_update_rate_Hz"])
