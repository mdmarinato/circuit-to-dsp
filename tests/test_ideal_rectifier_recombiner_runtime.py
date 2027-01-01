"""Actual compiled scope and independent ideal reference replay."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_ideal_rectifier_recombiner_runtime import ROOT,PRIOR,source,measure,fixtures,render


class IdealRectifierRecombinerRuntimeTest(TestCase):
    def test_receipt_and_replay(self):
        raw=(ROOT/"database/source-revision-audits/ideal-rectifier-recombiner-runtime-727.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"040b55227b5e0a719a93d1fa0dfd960355eb0aa2bd8506519571cf6bf90aa08c")
        r=json.loads(raw)
        self.assertEqual(r["prior_receipt_sha256"],PRIOR)
        self.assertEqual(r["source_sha256"],sha256(source().encode()).hexdigest())
        self.assertEqual(r["scalar_comparisons_per_host"],73728)
        self.assertTrue(r["pass"] and r["all_four_patch_masks"] and r["ideal_sign_routing"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
        current=measure()
        self.assertTrue(current["pass"] and current["JS_repeat_partition_exact"] and current["native_repeat_exact"])
        self.assertEqual(current["source_sha256"],r["source_sha256"])
        self.assertFalse(current["actual_diode_switching_and_hardware_qualified"])

    def test_scope(self):
        x=fixtures();x[1,5]=.5
        with self.assertRaises(ValueError):render(x)
        x=fixtures();x[1,0]=.11
        with self.assertRaises(ValueError):render(x)
        x=fixtures();x[0,0]=.01
        with self.assertRaises(ValueError):render(x)
