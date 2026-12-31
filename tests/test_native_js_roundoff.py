"""Independent Decimal reference and fixed JS residual attribution controls."""
import unittest
from decimal import localcontext
from pathlib import Path
from tempfile import TemporaryDirectory
import numpy as np

from scripts import check_native_js_roundoff as study
from scripts import check_nominal_rate_fidelity as rates
from scripts import check_polyphase_host_fidelity as poly


class NativeJSRoundoffTests(unittest.TestCase):
    def test_exact_and_rounded_coefficients_are_distinct(self):
        case=next(c for c in rates.population() if c.name=="higher_q_rlc:0")
        with localcontext() as ctx:
            ctx.prec=70
            b,a=study.coefficients(case,"C",False)
            rb,ra=study.coefficients(case,"C",True)
        self.assertNotEqual(b,rb)
        self.assertNotEqual(a,ra)
        f=np.zeros(32);f[0]=1.
        for r in (False,True):
            low=study.decimal_trace(f,case,"C",r,70)
            high=study.decimal_trace(f,case,"C",r,90)
            np.testing.assert_array_equal(low,high)
            self.assertTrue(np.isfinite(low).all())

    def test_independent_causal_fir_phase(self):
        if np.finfo(np.longdouble).eps>=np.finfo(float).eps:
            self.skipTest("extended precision unavailable")
        rng=np.random.default_rng(7);x=rng.uniform(-.2,.2,512)
        high=poly.interpolate(x,study.FACTOR)
        actual=study.decimate_extended(high)
        np.testing.assert_allclose(actual,poly.decimate(high,study.FACTOR),atol=1e-15,rtol=0)
        with self.assertRaisesRegex(ValueError,"frames"):
            study.decimate_extended(high[:-1])

    def test_actual_original_gate_and_signed_closure(self):
        d=np.array([1.,-.5,.1],dtype=np.longdouble)
        r=d+np.longdouble("2e-10")
        j=r+np.longdouble("3e-10")
        c=d-np.longdouble("7e-10")
        result=study.residuals(j,c,d,r)
        self.assertFalse(result["original_gate_ok"])
        self.assertLess(result["closure_peak"],1e-13)
        self.assertGreater(result["peak"]["C_minus_J"],1e-9)

    def test_frozen_prior_hash_and_fixed_population(self):
        self.assertEqual(len(study.REFUSED),4);self.assertEqual(len(study.CONTROLS),4)
        self.assertFalse(set(study.REFUSED)&set(study.CONTROLS))
        with TemporaryDirectory() as t:
            p=Path(t)/"bad.json";p.write_text("{}")
            with self.assertRaisesRegex(ValueError,"exact checkpoint"):
                study.prior_map(p)
