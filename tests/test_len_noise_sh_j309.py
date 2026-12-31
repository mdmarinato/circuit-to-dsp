"""Exact manufacturer PDF binding and model-channel DC boundaries."""
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from scripts.check_len_noise_sh_j309 import ROOT,PDF_SHA,reference,source_models

class LenNoiseSHJ309Test(TestCase):
    def test_exact_receipt(self):
        raw=(ROOT/"database/source-revision-audits/len-noise-sh-j309-543.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"5431ca8d4be2473041a3bf6054ce4814bd63c70fbb4b53246474cb7fb3c7ed26")
        r=json.loads(raw);self.assertEqual(r["manufacturer_pdf_sha256"],PDF_SHA)
        self.assertEqual(r["manufacturer_suggested_gmin_S"],102e-15)
        self.assertEqual(r["model_names"],["J309-H","J309-L","J309-M"])
        self.assertEqual((r["observations"],r["passes"]),(72,72))
        self.assertLess(max(x["absolute_error_A"]for x in r["rows"]),1e-12)
        self.assertGreater(r["wrong_VTO_zero_drain_error_A"],.019)
        for flag in ("actual_gate_leakage_qualified","actual_JFET_sample_hold_qualified","installed_J309_corner_verified","whole_circuit_DSP_qualified"):
            self.assertFalse(r[flag])
    def test_piecewise_and_unverified_source(self):
        p={"VTO":"-2","BETA":"1m","LAMBDA":"0"}
        self.assertEqual(reference(p,-3,1),0)
        self.assertAlmostEqual(reference(p,0,1),.003)
        self.assertAlmostEqual(reference(p,0,3),.004)
        with TemporaryDirectory() as t:
            f=Path(t)/"model.pdf";f.write_bytes(b"not manufacturer PDF")
            with self.assertRaisesRegex(ValueError,"documentation differs"):source_models(f)
