"""Complete active trace receipt must retain scalar and graph evidence."""
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import shutil
import unittest

import numpy as np

from scripts import check_mna_active_conservation as active
from scripts import check_mna_active_time_conservation as study
from scripts.verify_mna_active_time_conservation import verify, compare_prior, BYTES, SAMPLES

ROOT=Path(__file__).resolve().parents[1]


@unittest.skipUnless(np.finfo(np.longdouble).eps<np.finfo(float).eps
                     and (ROOT/"node_modules/.bin/vultc").is_file()
                     and shutil.which("node") and shutil.which("c++"),
                     "Wide reference, pinned Vult, Node and C++ required")
class ActiveTemporalReceiptTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        retained=[]
        cls.report=study.run(retain=retained)
        cls.payload=study.trace_payload(retained)
        cls.report.update(trace_format=study.TRACE_FORMAT,trace_payload_bytes=len(cls.payload),
                          trace_payload_sha256=sha256(cls.payload).hexdigest())

    def test_complete_trace_verifier_retains_individual_refusals(self):
        result=verify(self.report,self.payload)
        self.assertEqual(result["status"],"incomplete")
        self.assertEqual(result["fully_qualified"],3)
        self.assertEqual(result["graph_coherent"],6)
        self.assertEqual(result["controls_detected"],24)
        self.assertEqual(result["js_qualified"],52)
        self.assertEqual(result["native_qualified"],49)
        self.assertEqual(result["traces"],156)
        self.assertEqual(result["trace_bytes"],BYTES)
        self.assertFalse(result["remeasured"])

    def test_changed_reference_and_native_trace_fail_even_with_new_payload_hash(self):
        for offset,value,reason in ((0,.123,"unreduced reference"),(2*SAMPLES,1e-50,"non-binary32")):
            values=np.frombuffer(self.payload,dtype="<f8").copy()
            values[offset]=value
            altered=values.tobytes()
            report=deepcopy(self.report);report["trace_payload_sha256"]=sha256(altered).hexdigest()
            with self.subTest(offset=offset),self.assertRaisesRegex(ValueError,reason):
                verify(report,altered)
        with self.assertRaisesRegex(ValueError,"bundle identity"):
            verify(self.report,self.payload[:-8])

    def test_changed_source_flags_relations_and_controls_refuse(self):
        for mutate in (
            lambda row:next(iter(row["probes"].values())).update(source_sha256="0"*64),
            lambda row:next(iter(row["probes"].values())).update(native_passed=False),
            lambda row:row["relations"]["native"].update(passed=False),
            lambda row:row["controls"].update({"voltage_branch:VIN":False}),
        ):
            report=deepcopy(self.report);mutate(report["cases"][0])
            with self.assertRaises(ValueError):
                verify(report,self.payload)

    def test_prior_scalar_comparison_detects_changed_identity(self):
        prior={"status":"incomplete","cases":[]}
        for case,row in zip(active.POPULATION,self.report["cases"],strict=True):
            old={"name":case.name,"input_sha256":row["input_sha256"],
                 "reference_diagnostics":row["reference_diagnostics"],
                 "netlist_sha256":sha256(active.reference_deck(case).encode()).hexdigest(),"probes":{}}
            for label,p in row["probes"].items():
                old["probes"][label]={"source_sha256":p["source_sha256"],"ordered_js_sha256":p["js_identity"],
                    "native_identity":p["native_identity"],"ordered_reference":p["js_reference"],
                    "native_waveform":p["native_waveform"],"ordered_terminal":p["js_terminal"],
                    "native_terminal":p["native_terminal"],"js_passed":p["js_passed"],"native_passed":p["native_passed"]}
            prior["cases"].append(old)
        self.assertEqual(compare_prior(self.report,prior),52)
        next(iter(prior["cases"][0]["probes"].values()))["source_sha256"]="0"*64
        with self.assertRaisesRegex(ValueError,"Prior active scalar"):
            compare_prior(self.report,prior)
