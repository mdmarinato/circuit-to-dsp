"""The top three original indices are zeros, never silently repaired."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_super_chorus_controls import ROOT,expected

class SuperChorusControlsTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/super-chorus-controls-803.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"399b76a1c3a5d16c4ec654bc589fbc5b89babcc7cb06641327586a13627098b0")
        r=json.loads(raw)
        self.assertEqual((r["indices"],r["exact_bitwise_pair_matches"],r["max_absolute_difference"]),(1024,1024,0))
        self.assertEqual(r["zero_indices"],[1021,1022,1023])
        self.assertEqual(r["downward_transition_indices"],[1021])
        self.assertEqual(r["12bit_shifted_ADC_codes_for_zero_indices"],list(range(4084,4096)))
        self.assertGreater(r["index_1020_rate_and_amount"][0],74.5)
        self.assertFalse(r["physical_ADC_range_and_knob_tracking_qualified"])
    def test_independent_recurrence(self):
        vals=",".join(["0.5"]*1021)
        a=expected({"float_expo_table.c":("float float_expo_table[1024]={"+vals+"};").encode()})
        self.assertGreater(a[1020,0],37.4)
        self.assertTrue((a[-3:]==0).all())
