"""Actual forced translated comparator crossings, including extreme summing node excursions."""
from hashlib import sha256
import json
from unittest import TestCase
from scripts.check_len_lfo_analog_comparator import ROOT,RAILS,FRACTIONS,LOADS,RISE_START,RISE_END,FALL_END,TL074_SHA


class LenLfoAnalogComparatorTests(TestCase):
    def test_exact_forced_transition_population_no_qualification(self):
        raw=(ROOT/"database/source-revision-audits/len-lfo-analog-comparator-448.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(), "da6245c3a95462c1019026d5f4efebe547a9b97f50277737e49d7f154a45c59f")
        r=json.loads(raw)
        self.assertEqual(r["selected_model_sha256"],TL074_SHA)
        self.assertEqual(len(r["rows"]),len(RAILS)*len(FRACTIONS)*len(LOADS))
        for v in r["rows"]:
            self.assertTrue(v["observed"])
            self.assertTrue(v["one_transition_each_ramp"])
            self.assertLessEqual(v["forced_range_max_error_v"],1e-7)
            rise,fall=v["rising_crossings"][0],v["falling_crossings"][0]
            self.assertTrue(RISE_START<=rise["time_s"]<=RISE_END)
            self.assertTrue(RISE_END<=fall["time_s"]<=FALL_END)
            self.assertGreater(rise["forced_range_v"],0)
            self.assertLess(fall["forced_range_v"],0)
        self.assertGreater(max(abs(v["summing_v"]) for row in r["rows"] for k in ("rising_crossings","falling_crossings") for v in row[k]),9)
        self.assertFalse(r["actual_comparator_qualified"])
        self.assertFalse(r["actual_original_vendor_model_qualified"])
        self.assertFalse(r["oscillation_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
