"""Pin the authored clock configuration separately from physical timing."""
import json
from fractions import Fraction
from hashlib import sha256
from unittest import TestCase
from scripts.check_super_room_clock import ROOT, EXTRA, number

class SuperRoomClockTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/super-room-clock-823.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"f652b3082ca519dff12778b60e643f75d19b9b15b2292bb38cca9d65a7a7ba06")
        r=json.loads(raw)
        self.assertEqual(r["additional_exact_assets"],EXTRA)
        m,n,p=r["PLL_M_N_R"]
        clock=Fraction(r["nominal_HSI_Hz"]*n,m*p)
        self.assertEqual(clock,Fraction(56000000))
        for k in ("2","3"):
            t=r["timers"][k]
            self.assertEqual(Fraction(t["nominal_update_rate_hz"]),clock/((t["prescaler"]+1)*(t["arr"]+1)))
        self.assertEqual((r["declared_sample_rate_hz"],r["declared_smoother_rate_hz"]),(32000,53000))
        self.assertNotEqual(Fraction(r["timers"]["2"]["nominal_update_rate_hz"]),32000)
        self.assertAlmostEqual(r["conditional_LFO_parameter_ratio"],0.6172878125398861)
        self.assertEqual((r["ADC1_control_bits"],r["ADC2_signal_bits"],r["source_ADC_and_DAC_center_counts"]),(10,12,2047))
        self.assertFalse(r["actual_clock_and_interrupt_latency_measured"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
    def test_ambiguous_declaration_refused(self):
        with self.assertRaises(ValueError):
            number(r"X=(\d+)","X=1 X=2")
        with self.assertRaises(ValueError):
            number(r"X=(\d+)","X=invalid")
