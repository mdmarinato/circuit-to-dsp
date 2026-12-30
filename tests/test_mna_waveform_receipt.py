"""Deterministic waveform trace identities and peak witness fail-closed checks."""
from copy import deepcopy
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import numpy as np

from circuit2vult.automatic import convert
from scripts import check_mna_reduction as audit
from scripts.mna_waveform_receipt import peak_witness,validate_peak,waveform_sha
from scripts.verify_mna_receipt import validate_report

ROOT=Path(__file__).resolve().parents[1]


class PeakWitnessTests(unittest.TestCase):
    def test_canonical_hash_and_peak_pair(self):
        a=np.array([0.,.125,-.5]);b=np.array([0.,.25,-.25])
        w=peak_witness(a,b,unit="V")
        self.assertEqual(w["index"],2)
        self.assertEqual(w["peak_abs"],.25)
        self.assertEqual(w["left_sha256"],waveform_sha(a.astype(">f8")))
        validate_peak(w,.25,unit="V",samples=3,limit=.25,left_sha=waveform_sha(a),right_sha=waveform_sha(b))
        for key,altered in (("index",3),("unit","A/V"),("left",1.),
                            ("left_sha256","0"*64),("samples",2),("peak_abs",.125)):
            with self.subTest(key=key):
                bad={**w,key:altered}
                with self.assertRaises(ValueError):
                    validate_peak(bad,.25,unit="V",samples=3,limit=.25,left_sha=waveform_sha(a))
        # A consistent altered pair cannot be authenticated from a
        # trace digest alone without the underlying trace.
        validate_peak({**w,"left":0.},.25,unit="V",samples=3,limit=.25)
        with self.assertRaises(ValueError):peak_witness([1,2],[1],unit="V")


@unittest.skipUnless((ROOT/"node_modules/.bin/vultc").is_file() and shutil.which("node") and shutil.which("c++"),
                     "Pinned Vult, Node and C++ required")
class RealWitnessTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp=TemporaryDirectory();cls.addClassCleanup(temp.cleanup)
        cls.root=Path(temp.name);cls.path=ROOT/"examples/series_rlc_high_pass.cir";cls.data=cls.path.read_bytes()
        out=cls.root/"good"
        r=convert(cls.path,out,mna_kernel_rlc=True)
        if r["status"]!="passed":raise AssertionError(r.get("mna_audit",{}).get("reason"))
        import json
        cls.report=json.loads((out/"report.json").read_text())
        cls.deck=(out/"circuit.cir").read_bytes();cls.source=(out/"Circuit.vult").read_bytes()

    def test_actual_native_probe_product_and_nonimpulse_trace_links(self):
        result,*_=validate_report(self.data,self.deck,self.source,self.report,profile="rlc-kernel")
        self.assertEqual(result["integrity"],"verified")
        audit_row=self.report["mna_audit"]
        product=audit_row["product"];out=audit_row["probes"]["node:out"]
        self.assertEqual(product["product_waveform_witness"]["right_sha256"],out["impulse_js_sha256"])
        self.assertEqual(product["native_product_witness"]["right_sha256"],out["native_float32"]["impulse_native_sha256"])
        self.assertEqual(audit_row["probes"]["inductor:l1"]["native_float32"]["waveform_witness"]["unit"],"A/V")

    def test_cross_link_mutations_block_integrity(self):
        for change in (
            lambda r:r["mna_audit"]["probes"]["inductor:l1"]["native_float32"]["waveform_witness"].__setitem__("left",1.),
            lambda r:r["mna_audit"]["product"]["product_waveform_witness"].__setitem__("right_sha256","0"*64),
            lambda r:r["mna_kernel"]["comparison"]["waveform_witness"].__setitem__("left_sha256","0"*64),
            lambda r:r["mna_kernel"]["comparison"]["nonimpulse"]["native_witness"].__setitem__("right_sha256","0"*64),
            lambda r:r["mna_audit"].__setitem__("impulse_stimulus_sha256","0"*64),
        ):
            row=deepcopy(self.report);change(row)
            with self.assertRaises(ValueError):
                validate_report(self.data,self.deck,self.source,row,profile="rlc-kernel")

    def test_bad_nonimpulse_peak_pair_blocks_real_publication(self):
        old=audit.series_rlc_candidate
        def mutate(*args,**kwargs):
            source,row=old(*args,**kwargs)
            row["nonimpulse"]["native_witness"]["right"]=10.
            return source,row
        out=self.root/"bad"
        with patch.object(audit,"series_rlc_candidate",side_effect=mutate):
            result=convert(self.path,out,mna_kernel_rlc=True)
        self.assertEqual(result["status"],"unverified")
        self.assertFalse(out.exists())
