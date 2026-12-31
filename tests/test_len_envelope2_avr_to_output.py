"""Observed nonuniform DAC-to-output receipt and analytical uniform control."""
from hashlib import sha256
import json
from unittest import TestCase
import numpy as np
from scripts.check_len_envelope2_avr_to_output import ROOT,TRACE_SHA,DT,ideal
from scripts.check_len_envelope2_code_to_output import ideal as earlier


class LenEnvelope2AVRToOutputTests(TestCase):
    def test_exact_nonuniform_receipt(self):
        raw=(ROOT/"database/source-revision-audits/len-envelope2-avr-to-output-506.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"1885c03851ef344827fd4fda529641147a125871a4a9da032d0c4465755c3f87")
        r=json.loads(raw)
        self.assertEqual(r["original_AVR_trace_sha256"],TRACE_SHA)
        self.assertEqual(r["selected_frame_range_inclusive"],[2477,3278])
        self.assertEqual(r["selected_latch_frames"],802)
        self.assertEqual(r["observed_latch_interval_cycles_min_max"],[691,910])
        self.assertEqual((r["cases_passed"],r["output_comparisons"]),(12,9612))
        self.assertLess(max(x["output_max_ideal_error_v"] for x in r["rows"]),.002035)
        self.assertGreater(max(x["uniform_latch_timing_mutant_max_ideal_difference_v"] for x in r["rows"]),.019)
        self.assertEqual(sum(x["above_30mV"] for x in r["rows"]),0)
        for k in ("actual_DAC_timing_qualified","all_deadlines_qualified","installed_parts_verified","whole_circuit_DSP_qualified"):
            self.assertFalse(r[k])
        self.assertEqual(r["physical_fidelity"],"not_run")

    def test_uniform_reference_and_nonuniform_control(self):
        v=np.array([0,300,1000,2000,5,0])
        t=np.arange(len(v))*DT;q=t+DT/2
        for r,c in ((24000,3.3e-9),(30000,1e-9)):
            known=earlier(v,r,c,10000)
            np.testing.assert_allclose(ideal(t,v,q,r,c,10000),known,rtol=0,atol=1e-12)
            changed=t.copy();changed[2]+=DT/5
            self.assertGreater(np.max(abs(ideal(changed,v,q,r,c,10000)-known)),.01)
