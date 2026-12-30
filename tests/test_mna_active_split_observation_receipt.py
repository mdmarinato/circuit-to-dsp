"""Compact split witnesses reconcile sample arithmetic and preserve refusals."""
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import shutil
import unittest

import numpy as np

from scripts import check_mna_active_conservation as active
from scripts import check_mna_active_split_observation as study
from scripts.verify_mna_active_split_observation import verify, compare_priors, TRACE_BYTES

ROOT=Path(__file__).resolve().parents[1]


@unittest.skipUnless(np.finfo(np.longdouble).eps<np.finfo(float).eps
                     and (ROOT/"node_modules/.bin/vultc").is_file()
                     and shutil.which("node") and shutil.which("c++"),
                     "Wide reference, pinned Vult, Node and C++ required")
class SplitObservationReceiptTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.retained=[]
        cls.report=study.run(retain=cls.retained)
        cls.payload=study.trace_payload(cls.retained)
        cls.full=deepcopy(cls.report)
        cls.full.update(trace_format=study.TRACE_FORMAT,trace_payload_bytes=len(cls.payload),
                        trace_payload_sha256=sha256(cls.payload).hexdigest())

    def test_reconcile_measured_population_without_promoting_scalar_refusals(self):
        result=verify(self.report)
        self.assertTrue(result["verified"])
        self.assertEqual(result["scalar_qualified"],6)
        self.assertEqual(result["external_pair_qualified"],14)
        self.assertEqual(result["roundtrip_exact"],14)
        self.assertEqual(result["low_sign_detected"],10)
        self.assertFalse(result["remeasured"])

    def test_source_sample_and_decision_mutations_fail_closed(self):
        def change_high(row):
            sample=row["sample_witness"][0]
            sample["high"]=float(np.float32(sample["high"]+1.))
        mutations=(
            lambda row: row["source_sha256"].update(low="0"*64),
            change_high,
            lambda row: row["sample_witness"][0].update(reference=123.),
            lambda row: row["sample_witness"].append(row["sample_witness"][0]),
            lambda row: row["trace_hashes"].update(pair="0"*64),
            lambda row: row.update(pair_passed=False),
            lambda row: row.update(scalar_passed=True),
            lambda row: row.update(roundtrip_exact=False),
            lambda row: row["low_sign_control"].update(right=123.),
        )
        for mutate in mutations:
            report=deepcopy(self.report);mutate(report["cases"][0])
            with self.subTest(mutate=mutate),self.assertRaises(ValueError):
                verify(report)
        report=deepcopy(self.report);report["cases"].pop()
        with self.assertRaises(ValueError):
            verify(report)

    def test_complete_split_traces_reconcile_every_observation(self):
        result=verify(self.full,payload=self.payload)
        self.assertEqual(result["traces_verified"],70)
        self.assertEqual(result["trace_bytes"],TRACE_BYTES)
        self.assertEqual(result["scalar_qualified"],6)
        self.assertEqual(result["external_pair_qualified"],14)
        self.assertEqual(result["roundtrip_exact"],14)
        with self.assertRaisesRegex(ValueError,"requires its complete file"):
            verify(self.full)
        with self.assertRaisesRegex(ValueError,"artifact identity"):
            verify(self.report,payload=self.payload)
        with self.assertRaisesRegex(ValueError,"partial"):
            study.trace_payload(self.retained[:-1])
        changed=list(self.retained)
        first=changed[0];changed[0]=("wrong",*first[1:])
        with self.assertRaisesRegex(ValueError,"identity"):
            study.trace_payload(changed)

    def test_changed_complete_trace_refused_even_with_updated_artifact_hash(self):
        samples=len(study.inputs()["impulse"])
        for index,value,reason in ((0,.123,"complete trace witness"),
                                   (2*samples,1e-50,"non-binary32"),
                                   (4*samples,.123,"complete reference")):
            values=np.frombuffer(self.payload,dtype="<f8").copy()
            values[index]=value
            altered=values.tobytes()
            report=deepcopy(self.full);report["trace_payload_sha256"]=sha256(altered).hexdigest()
            with self.subTest(index=index),self.assertRaisesRegex(ValueError,reason):
                verify(report,payload=altered)
        with self.assertRaisesRegex(ValueError,"artifact identity or length"):
            verify(self.full,payload=self.payload[:-8])

    def test_optional_recorded_scalar_comparison_detects_changed_prior_witness(self):
        priors={}
        for signal in ("impulse","nonimpulse"):
            by_name={c.name:{"name":c.name,"probes":{}} for c in active.POPULATION}
            priors[signal]={"status":"incomplete","cases":list(by_name.values())}
            for row in self.report["cases"]:
                if row["signal"]!=signal:
                    continue
                target=by_name[row["case"]]
                target["input_sha256"]=row["input_sha256"]
                target["netlist_sha256"]=row["netlist_sha256"]
                target["probes"][row["probe"]]={
                    "source_sha256":row["source_sha256"]["scalar"],
                    ("js_sha256" if signal=="impulse" else "ordered_js_sha256"):row["scalar_js_sha256"],
                    "native_identity":row["native_identity"]["scalar"],
                    ("native_waveform_witness" if signal=="impulse" else "native_waveform"):row["scalar_waveform"],
                    ("float32_floor_witness" if signal=="impulse" else "float32_floor"):row["float32_floor"],
                    "native_passed":row["scalar_passed"],
                }
        self.assertEqual(compare_priors(self.report,priors["impulse"],priors["nonimpulse"]),14)
        changed=deepcopy(priors["impulse"])
        target=next(c for c in changed["cases"] if c["name"]=="finite_follower")
        target["probes"]["node:raw"]["source_sha256"]="0"*64
        with self.assertRaisesRegex(ValueError,"Prior scalar"):
            compare_priors(self.report,changed,priors["nonimpulse"])
