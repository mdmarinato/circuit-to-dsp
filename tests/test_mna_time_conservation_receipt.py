"""Full temporal sample evidence is bounded and can be reconciled independently."""
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import shutil
import unittest

import numpy as np

from scripts import check_mna_time_conservation as study
from scripts.verify_mna_time_conservation import verify,BYTES

ROOT=Path(__file__).resolve().parents[1]
WIDE=np.finfo(np.longdouble).eps<np.finfo(float).eps


class TracePayloadScope(unittest.TestCase):
    def test_partial_bundle_is_refused(self):
        with self.assertRaises(ValueError):
            study.trace_payload([])
        with self.assertRaises(ValueError):
            verify({},b"")


@unittest.skipUnless(WIDE and (ROOT/"node_modules/.bin/vultc").is_file() and shutil.which("node") and shutil.which("c++"),
                     "Wide reference, pinned Vult, Node and C++ required")
class RealTemporalReceipt(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        retained=[]
        cls.report=study.run(retain=retained)
        cls.payload=study.trace_payload(retained)
        cls.report.update(trace_format=study.TRACE_FORMAT,trace_payload_bytes=len(cls.payload),
                          trace_payload_sha256=sha256(cls.payload).hexdigest())

    def test_full_evidence_reconciles_without_promoting_tail_refusal(self):
        self.assertEqual(len(self.payload),BYTES)
        self.assertEqual(verify(self.report,self.payload),
                         {"verified":True,"status":"incomplete","population":6,"fully_qualified":5,
                          "traces":90,"trace_bytes":BYTES,"remeasured":False,"authenticity":"not_verified"})

    def test_changed_reference_trace_and_hash_refused(self):
        payload=bytearray(self.payload)
        payload[0:8]=np.asarray([.1],dtype="<f8").tobytes()
        report=deepcopy(self.report)
        report["trace_payload_sha256"]=sha256(payload).hexdigest()
        with self.assertRaisesRegex(ValueError,"reference trace differs"):
            verify(report,bytes(payload))

    def test_tampered_flags_relations_and_source_refused(self):
        for mutate in (
            lambda r:r["cases"][0]["probes"]["node:middle"].update(source_sha256="0"*64),
            lambda r:r["cases"][0]["relations"]["native"].update(passed=False),
            lambda r:r["cases"][2]["probes"]["node:middle"].update(native_passed=True),
            lambda r:r["cases"][0]["controls"].update({"voltage_branch:VIN":False}),
        ):
            report=deepcopy(self.report);mutate(report)
            with self.assertRaises(ValueError):
                verify(report,self.payload)
