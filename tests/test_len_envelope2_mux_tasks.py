"""Original host mux and LED task trace, with bounded logical timing only."""
from hashlib import sha256
import json
from unittest import TestCase
from scripts.check_len_envelope2_mux_tasks import ROOT,TIMES

class LenEnvelope2MuxTaskTests(TestCase):
    def test_actual_original_task_receipt(self):
        raw=(ROOT/"database/source-revision-audits/len-envelope2-mux-tasks-461.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"379a44844eb800be7d1c0739a6513d6cd9669471623b02a544286e0185e2294f")
        r=json.loads(raw)
        self.assertEqual(r["caller_timestamps"],list(TIMES))
        self.assertEqual(r["observed_control_task_ticks"],[50,100,151,201,305])
        self.assertEqual(r["observed_LED_task_ticks"],[3,6,49,53,98,109,151,200,250,305])
        self.assertEqual(r["control_ADC_reads"],40)
        self.assertEqual(r["LED_code_mapping_comparisons"],4096)
        self.assertEqual(r["trace_rows"],8294)
        self.assertTrue(r["repeat_exact"])
        for name in ("AVR_millis_wrap_equivalence_verified","ADC_mux_settling_measured","physical_PWM_measured","whole_circuit_DSP_qualified"):
            self.assertFalse(r[name])
