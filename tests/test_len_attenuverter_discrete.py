import json
from pathlib import Path
from unittest import TestCase
import numpy as np
from scripts.check_len_attenuverter_discrete import coefficients,joint_source,RATES
from scripts.check_len_attenuverter_mask_holdout import qualified_fits,FRACTIONS
from scripts.check_len_attenuverter_signal_fit import evaluate

ROOT=Path(__file__).resolve().parents[1]

class AttenuverterDiscreteTests(TestCase):
    def test_mapped_response_and_nonminimum_phase_zero(self):
        fits=qualified_fits()
        for rate in RATES:
            f=np.array([125,500,1000,5000,10000])
            z=np.exp(-2j*np.pi*f/rate)
            mapped=rate/np.pi*np.tan(np.pi*f/rate)
            for fit in fits.values():
                b,a=coefficients(fit,rate)
                expected=evaluate(fit,mapped)
                got=np.polynomial.polynomial.polyval(z,b)/np.polynomial.polynomial.polyval(z,a)
                np.testing.assert_allclose(got,expected,atol=1e-10,rtol=1e-10)
                self.assertTrue(np.all(abs(np.roots(a))<1))
        # The analog RHP zero is retained, not removed by a minimum-phase assumption.
        b,_=coefficients(fits[(12,FRACTIONS[0],False,1,2)],48000)
        self.assertGreater(max(abs(np.roots(b))),1)
    def test_explicit_normal_and_ac_deviation_scope(self):
        f=qualified_fits()
        src=joint_source(f,12,(True,False,False),FRACTIONS[0],192000)
        self.assertIn("val u2 = u1;",src)
        self.assertIn("return (y0, y1 + y2);",src)
        src=joint_source(f,12,(False,True,True),FRACTIONS[0],192000)
        self.assertIn("val u1 = 0.0;",src)
        self.assertIn("return (y0, y1);",src)
        with self.assertRaises(ValueError):joint_source(f,12,(True,True,True),(.2,.8),192000)
    def test_actual_compiled_receipt_preserves_nominal_and_mapped_limits(self):
        r=json.loads((ROOT/"database/source-revision-audits/len-attenuverter-discrete-235.json").read_text())
        self.assertEqual((len(r["observations"]),len(r["implementation"])),(1440,48))
        for rate,nom,mapped in ((48000,228,240),(96000,288,288),(192000,294,336),(384000,324,336)):
            rows=[v for v in r["observations"] if v["rate"]==rate]
            for k,n in (("nominal",nom),("mapped",mapped)):
                self.assertEqual(sum(v[k].get("JS_pass",False) for v in rows),n)
                self.assertEqual(sum(v[k].get("native_pass",False) for v in rows),n)
        self.assertFalse(r["whole_circuit_DSP_qualified"])
