"""Actual three-word output sequence and separate cadence, not waveform oracle."""
from hashlib import sha256
import json
from unittest import TestCase
from scripts.check_len_digilfo_avr_frames import ROOT,ELF_SHA,SIM_REV,LIB_SHA,parse

class LenDigiLFOAVRFramesTest(TestCase):
    def test_exact_capture_receipt(self):
        raw=(ROOT/"database/source-revision-audits/len-digilfo-avr-frames-569.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"b5676c9e7723ba070a635a7a52f0dab19d86ac86dc4d0766969b74c811fc211e")
        r=json.loads(raw);self.assertEqual((r["exact_ELF_sha256"],r["simavr_revision"],r["simavr_library_sha256"]),(ELF_SHA,SIM_REV,LIB_SHA))
        self.assertEqual((r["total_complete_frames"],r["total_SPI_words"]),(7473,22419))
        self.assertEqual([x["mode_frame_counts"]for x in r["observations"]],[{"1":2491},{"0":1464,"1":1027},{"1":2491}])
        self.assertEqual([x["ISR_duration_cycles_min_max"]for x in r["observations"]],[[635,635],[459,635],[635,635]])
        self.assertTrue(r["repeated_traces_exact"]);self.assertTrue(r["wrong_select_and_CTC_mutants_refused"])
        self.assertFalse(r["independent_waveform_word_oracle_qualified"]);self.assertFalse(r["actual_physical_SCK_edges_measured"])
    def test_incomplete_trace_refused(self):
        with self.assertRaises(ValueError):parse(b"registers,1,80,1,0,9,799\n")
