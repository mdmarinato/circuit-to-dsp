"""Actual source range, ADC and delayed waveform-task observations."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_len_digilfo_avr_dynamic import ROOT,cv_code

class LenDigiLFOAVRDynamicTest(TestCase):
    def test_actual_receipt(self):
        raw=(ROOT/"database/source-revision-audits/len-digilfo-avr-dynamic-572.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"9aeb932a2d924ff7ff7e94c2865ff5587100eeb1b82b9c9d985d17de87316c2c")
        r=json.loads(raw);o=r["observations"]
        self.assertEqual((o["oracle"]["exact_SPI_word_comparisons"],o["oracle"]["exact_LED_value_comparisons"]),(19473,6491))
        self.assertEqual([x["independent_CV_code"]for x in o["stable_control_windows"]],[265,675,675,1227,592,459,410,0])
        self.assertEqual(sum(x["actual_stable_frames_matching_code_and_increment"]for x in o["stable_control_windows"]),5996)
        self.assertEqual([x["latency_cycles"]for x in o["wave_switch_observations"]],[647314,483316])
        self.assertTrue(r["repeated_actual_trace_exact"]);self.assertFalse(r["actual_panel_CV_calibration_verified"])
    def test_range_priority_and_knob_scale(self):
        self.assertEqual(cv_code(102,204,96),265)
        self.assertEqual(cv_code(102,204,80),675)
        self.assertEqual(cv_code(102,204,48),470)
        self.assertEqual(cv_code(716,920,16),1227)
        self.assertNotEqual(cv_code(51,511,96),cv_code(51,511,96,True))
