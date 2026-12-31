"""Bind actual mux/ADC and RAM observations without external tool dependencies."""
from hashlib import sha256
import json
from unittest import TestCase
from scripts.check_len_envelope2_avr_mux import ROOT, ELF_SHA, LIB_SHA, ADDRESSES, FIELDS


class LenEnvelope2AVRMuxTests(TestCase):
    def test_observed_adc_and_parameter_ram(self):
        raw=(ROOT/"database/source-revision-audits/len-envelope2-avr-mux-501.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"53af0c27c1ab773eb2ea8f70f108da80762fa873bb84d1417e6935d9192232cb")
        r=json.loads(raw)
        self.assertEqual(r["exact_ELF_sha256"],ELF_SHA)
        self.assertEqual(r["simavr_library_sha256"],LIB_SHA)
        self.assertEqual(r["harness_source_sha256"],sha256((ROOT/"scripts/len_envelope2_avr_mux_probe.c").read_bytes()).hexdigest())
        self.assertEqual(r["RAM_symbol_addresses"],ADDRESSES)
        self.assertEqual(r["RAM_member_offset_bytes"],[list(x) for x in FIELDS])
        self.assertTrue(r["repeat_exact"])
        o,m=r["observed"],r["actual_wrong_mux"]
        self.assertEqual(o["adc_codes_in_task_order"],[20,40,204,409,61,81,613,818])
        self.assertEqual(o["decoded_RAM_parameters"],[[902416,412832,816,5294,0],[245949,42159,2452,39,1]])
        self.assertEqual(m["adc_codes_in_task_order"],[20,40,613,818,61,81,204,409])
        self.assertEqual(m["decoded_RAM_parameters"],[[902416,412832,2452,157,0],[245949,42159,816,1323,1]])
        for x in (o,m):
            self.assertEqual((x["completed_control_tasks"],x["ADC_conversions"],x["select_transitions"]),(3,24,6))
            self.assertTrue(x["actual_final_RAM_matches_independent_reference"])
        self.assertTrue(r["wrong_mux_refused_as_original"])
        self.assertNotEqual(r["exact_trace_sha256"],r["wrong_mux_trace_sha256"])
        for k in ("ADC_register_observation_is_firmware_read_timing","active_ADSR_frames_verified",
                  "whole_circuit_DSP_qualified"):
            self.assertFalse(r[k])
        self.assertEqual(r["physical_fidelity"],"not_run")
