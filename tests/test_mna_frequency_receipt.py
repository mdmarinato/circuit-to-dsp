"""Actual point witnesses for MNA frequency and current gates."""
from hashlib import sha256
from copy import deepcopy
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import numpy as np

from circuit2vult.automatic import convert
from scripts import check_mna_reduction as audit

ROOT=Path(__file__).resolve().parents[1]


def complex_values(pairs):
    array=np.asarray(pairs,dtype=float)
    return array[:,0]+1j*array[:,1]


@unittest.skipUnless((ROOT/"node_modules/.bin/vultc").is_file() and shutil.which("node") and shutil.which("c++"),
                     "Pinned Vult, Node and C++ required")
class FrequencyWitnessTests(unittest.TestCase):
    def check_receipt(self,r,native):
        self.assertEqual(r["frequency_points_schema"],"complex-pairs-v1")
        self.assertEqual(r["frequencies_hz"],audit.HZ.tolist())
        for name,row in [*r["probes"].items(),("product",r["product"])]:
            with self.subTest(probe=name):
                current=name.startswith("inductor:")
                key="peak_abs_error_a_per_v" if current else "peak_abs_error_v_per_v"
                p=row["frequency_points"]
                self.assertEqual(p["unit"],"A/V" if current else "V/V")
                self.assertEqual(len(row["source_sha256"]),64)
                ref,js=(complex_values(p[k]) for k in ("reference_re_im","js_re_im"))
                self.assertEqual(ref.shape,audit.HZ.shape)
                self.assertTrue(np.isfinite(ref).all() and np.isfinite(js).all())
                self.assertAlmostEqual(row[key],float(np.max(abs(js-ref))),places=14)
                self.assertTrue(np.allclose(js,ref,atol=audit.CURRENT_ATOL if current else audit.ATOL,
                                            rtol=audit.RTOL))
                if native:
                    cpp=complex_values(p["native_re_im"])
                    self.assertAlmostEqual(row["native_float32"][key],float(np.max(abs(cpp-ref))),places=14)
                    self.assertTrue(np.allclose(cpp,ref,atol=audit.NATIVE_CURRENT_ATOL if current else audit.NATIVE_VOLTAGE_ATOL,
                                                rtol=audit.NATIVE_RTOL))
                else:
                    self.assertNotIn("native_re_im",p)
        self.assertEqual(r["product"]["frequency_points"]["reference_re_im"],
                         r["probes"]["node:out"]["frequency_points"]["reference_re_im"])
        self.assertEqual(r["product"]["source_sha256"],r["product_source_sha256"])

    def test_rc_and_native_rlc_product_receipts(self):
        for name,opts,native in (("bridge_rc",{"mna_audit":True},False),
                                 ("series_rlc_high_pass",{"mna_kernel_rlc":True},True)):
            with self.subTest(case=name),TemporaryDirectory() as tmp:
                out=Path(tmp)/"out"
                report=convert(ROOT/"examples"/(name+".cir"),out,**opts)
                self.assertEqual(report["status"],"passed")
                receipt=report["mna_audit"]
                self.check_receipt(receipt,native)
                self.assertEqual(receipt["product_source_sha256"],sha256((out/"Circuit.vult").read_bytes()).hexdigest())


    def test_inconsistent_passed_receipt_blocks_actual_publication(self):
        path=ROOT/"examples/series_rlc_high_pass.cir"
        with TemporaryDirectory() as tmp:
            root=Path(tmp);good=convert(path,root/"good",mna_audit_rlc=True)["mna_audit"]
            mutations=(
                lambda r:r["probes"]["inductor:l1"]["frequency_points"]["js_re_im"][0].__setitem__(0,1.),
                lambda r:r["probes"]["inductor:l1"]["frequency_points"].__setitem__("unit","V/V"),
                lambda r:r["probes"].pop("inductor:l1"),
                lambda r:r["probes"]["inductor:l1"].__setitem__("positive","0"),
                lambda r:r["product"].__setitem__("source_sha256","0"*64),
            )
            for i,mutate in enumerate(mutations):
                with self.subTest(mutation=i):
                    receipt=deepcopy(good);mutate(receipt)
                    out=root/f"blocked{i}";out.mkdir()
                    with patch.object(audit,"compare_checked_product",return_value=receipt):
                        r=convert(path,out,mna_audit_rlc=True)
                    self.assertEqual(r["status"],"unverified",r)
                    self.assertEqual(r["mna_audit"]["status"],"blocked")
                    self.assertFalse(list(out.iterdir()))

    def test_inconsistent_native_points_block_candidate(self):
        path=ROOT/"examples/series_rlc_high_pass.cir"
        with TemporaryDirectory() as tmp:
            root=Path(tmp);good=convert(path,root/"good",mna_kernel_rlc=True)["mna_audit"]
            good["probes"]["inductor:l1"]["frequency_points"]["native_re_im"][0][0]=1.
            out=root/"blocked"
            with patch.object(audit,"compare_checked_product",return_value=good):
                r=convert(path,out,mna_kernel_rlc=True)
            self.assertEqual(r["status"],"unverified",r)
            self.assertEqual(r["mna_kernel"]["status"],"blocked")
            self.assertFalse(out.exists())
