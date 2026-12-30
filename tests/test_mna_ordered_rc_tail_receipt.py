"""Raw short/long RC traces preserve the original capture and all decisions."""
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import shutil
import unittest

import numpy as np

from scripts import check_mna_ordered_rc_tail as study
from scripts.verify_mna_ordered_rc_tail import BYTES,verify

ROOT=Path(__file__).resolve().parents[1]


@unittest.skipUnless(np.finfo(np.longdouble).eps<np.finfo(float).eps
                     and (ROOT/"node_modules/.bin/vultc").is_file()
                     and shutil.which("node") and shutil.which("c++"),
                     "Wide reference, pinned Vult, Node and C++ required")
class RCTailReceiptTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.retained=[]
        cls.report=study.run(retain=cls.retained)
        cls.payload=study.trace_payload(cls.retained)
        cls.report.update(trace_format=study.TRACE_FORMAT,trace_payload_bytes=len(cls.payload),
                          trace_payload_sha256=sha256(cls.payload).hexdigest())

    def test_complete_original_and_extended_traces(self):
        result=verify(self.report,self.payload)
        self.assertEqual(result["status"],"measured")
        self.assertEqual(result["original_js_qualified"],12)
        self.assertEqual(result["original_native_qualified"],14)
        self.assertEqual(result["extended_js_qualified"],20)
        self.assertEqual(result["extended_native_qualified"],20)
        self.assertEqual(result["prefix_traces_verified"],80)
        self.assertEqual(result["trace_bytes"],BYTES)
        self.assertFalse(result["remeasured"])
        with self.assertRaisesRegex(ValueError,"partial"):
            study.trace_payload(self.retained[:-1])

    def test_tampered_complete_payload_rejected_even_with_new_hash(self):
        n=study.ORIGINAL_SAMPLES
        for index,value,reason in ((0,.123,"reference trace"),(3*n,1e-50,"non-binary32"),
                                   (n,.123,"complete waveform")):
            arr=np.frombuffer(self.payload,dtype="<f8").copy()
            arr[index]=value
            altered=arr.tobytes()
            report=deepcopy(self.report);report["trace_payload_sha256"]=sha256(altered).hexdigest()
            with self.subTest(index=index),self.assertRaisesRegex(ValueError,reason):
                verify(report,altered)
        with self.assertRaisesRegex(ValueError,"artifact identity"):
            verify(self.report,self.payload[:-8])

    def test_original_refusal_prefix_and_source_cannot_be_promoted(self):
        for mutate in (
            lambda row: row["original"].update(status="passed"),
            lambda row: row["extended_diagnostic"]["probes"]["node:middle"]["diagnostic_prefix"].update(native_sha256="0"*64),
            lambda row: row["extended_diagnostic"]["probes"]["node:middle"].update(source_sha256="0"*64),
            lambda row: row.update(prefixes_verified=4),
        ):
            report=deepcopy(self.report);mutate(report["cases"][1])
            with self.assertRaises(ValueError):
                verify(report,self.payload)
