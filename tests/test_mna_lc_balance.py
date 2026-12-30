"""Physical voltage/current normalization and the additional waveform gate."""

import json
import math
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import numpy as np

from circuit2vult.automatic import convert
from circuit2vult.vultgen.linear_kernel import balance_lc_kernel, reduce_independent_storage
from scripts import check_mna_reduction as audit
from scripts.check_mna_series_variants import STRATA,ORDERS,deck,stimulus,run_case

ROOT=Path(__file__).resolve().parents[1]


def response(kernel,z):
    states=np.linalg.solve(np.eye(2)-z*np.asarray(kernel.transition),
                            np.asarray(kernel.drive)*(1+z))
    return np.asarray(kernel.observe)@states+kernel.direct


class BalanceTests(unittest.TestCase):
    def test_similarity_preserves_physical_observations_and_pole_eigenvalues(self):
        _,model=audit.checked_rlc_model(deck(STRATA[1],ORDERS[0]))
        for output,probe in (("out","node"),("c1","capacitor"),("l1","inductor")):
            original=reduce_independent_storage(model,output,probe=probe)
            alt,scale=balance_lc_kernel(model,original)
            self.assertEqual(scale,512.)
            self.assertEqual(math.frexp(scale)[0],.5)
            for z in (.2+.3j,np.exp(-.01j),np.exp(-.4j),np.exp(-2j)):
                np.testing.assert_allclose(response(alt,z),response(original,z),atol=1e-12,rtol=1e-10)
            np.testing.assert_allclose(np.sort_complex(np.linalg.eigvals(alt.transition)),
                                       np.sort_complex(np.linalg.eigvals(original.transition)),atol=1e-12)

    def test_stimulus_identity_unchanged(self):
        from hashlib import sha256
        self.assertEqual(sha256(stimulus().astype("<f8").tobytes()).hexdigest(),
                         "471ff017484520abcc8843b61a68b9c320f60139fb59c2292bee4b4fa18f31f8")


@unittest.skipUnless((ROOT/"node_modules/.bin/vultc").is_file() and shutil.which("node") and shutil.which("c++"),
                     "Pinned Vult, Node and C++ required.")
class NativeBalanceTests(unittest.TestCase):
    def test_two_previously_unqualified_nonimpulse_cases_now_pass(self):
        for order in ORDERS[:2]:
            with self.subTest(order=order):
                row=run_case(STRATA[1],order,False)
                self.assertEqual(row["status"],"passed",row)

    def test_actual_export_receipt_requires_nonimpulse_pass(self):
        with TemporaryDirectory() as tmp:
            root=Path(tmp);path=root/"input.cir";out=root/"out"
            path.write_bytes(deck(STRATA[1],ORDERS[0]))
            report=convert(path,out,mna_kernel_rlc=True)
            self.assertEqual(report["status"],"passed",report)
            saved=json.loads((out/"report.json").read_text())
            receipt=saved["mna_kernel"]["comparison"]
            self.assertEqual(receipt["nonimpulse"]["native_identity"]["generated_cpp_sha256"],
                             saved["mna_audit"]["product"]["native_float32"]["generated_cpp_sha256"])
            self.assertEqual(receipt["state_balance"]["current_scale_ohms"],512.)
            self.assertTrue(receipt["nonimpulse"]["passed"])
            self.assertLessEqual(receipt["nonimpulse"]["native_vs_js_peak_v"],1e-7)

    def test_only_nonimpulse_native_mutation_prevents_publication(self):
        original=audit.render_native
        def mutate(source,values):
            audio,identity=original(source,values)
            if len(values)==4096:
                audio=audio.copy()
                audio[100]+=1e-6
            return audio,identity
        with TemporaryDirectory() as tmp,patch.object(audit,"render_native",side_effect=mutate):
            root=Path(tmp);path=root/"input.cir";out=root/"out"
            path.write_bytes(deck(STRATA[0],ORDERS[0]))
            report=convert(path,out,mna_kernel_rlc=True)
            self.assertEqual(report["status"],"failed")
            self.assertLessEqual(report["mna_kernel"]["comparison"]["waveform_peak_v"],1e-10)
            self.assertFalse(report["mna_kernel"]["comparison"]["nonimpulse"]["passed"])
            self.assertFalse(out.exists())
