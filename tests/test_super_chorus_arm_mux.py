"""Actual six-state callback has a five-element source array."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_super_chorus_arm_mux import ROOT,ARRAY,RAW,EXTRA
class SuperChorusARMMuxTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/super-chorus-arm-mux-816.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"c11ba8b4962cb070d0f91024ef273a5784ca8b525b2349ee94f9cd40e0996397")
        r=json.loads(raw)
        self.assertEqual(r["additional_exact_assets"],EXTRA)
        self.assertEqual((r["callback_count"],r["declared_array_elements"],r["mux_cycle_length_observed"],r["out_of_bounds_array_stores"]),(24,5,6,4))
        for row in r["rows"]:
            i=row["callback_index"]%6
            self.assertEqual((row["mux_before"],row["mux_after"]),(i,(i+1)%6))
            self.assertEqual(row["store_address"],ARRAY+2*i)
            if i==5:self.assertEqual(row["store_address"],RAW)
        self.assertFalse(r["non_ADC1_side_effects"])
        self.assertFalse(r["actual_GPIO_analog_switch_settling_or_hardware_qualified"])
