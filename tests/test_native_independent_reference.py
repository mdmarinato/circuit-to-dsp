"""Independent stable physical JS reference, separate from original qualification."""
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

from scripts import check_native_independent_reference as study
from scripts import check_nominal_rate_fidelity as rates
from scripts import check_native_polyphase_host as native
from scripts import check_native_quantization_feedback as feedback
from scripts import check_oversampled_host_fidelity as direct
from scripts import check_polyphase_host_fidelity as poly


class IndependentReferenceTests(unittest.TestCase):
    def test_actual_two_orders_and_resistance_negative(self):
        if np.finfo(np.longdouble).eps>=np.finfo(float).eps:
            self.skipTest("extended precision unavailable")
        for name,out,rate in (("rc:0","C",192000),("higher_q_rlc:0","L",384000)):
            case=next(c for c in rates.population() if c.name==name)
            x=direct.series_nonimpulse_stimulus()
            fact=rate//48000
            source=study.reference_source(case,out,rate)
            s,_=native.js_render(source,x,fact)
            candidate,_=native.js_render(feedback.shaped_source(case,out,rate,"ordinary","all"),x,fact)
            high=poly.interpolate(x,fact)
            d70=study.decimal_trace(high,case,out,rate,70)
            d90=study.decimal_trace(high,case,out,rate,90)
            np.testing.assert_array_equal(d70,d90)
            d=study.extended_decimate(d70,fact)
            self.assertLessEqual(study.peak(s-d),1e-9)
            self.assertLessEqual(study.peak(candidate-s),1e-9)
            mutant,_=native.js_render(study.reference_source(case,out,rate,perturbed=True),x,fact)
            self.assertGreater(study.peak(mutant-s),1e-9)
            self.assertNotEqual(source,feedback.shaped_source(case,out,rate,"ordinary","all"))

    def test_guarded_reference_and_exact_prior(self):
        case=next(c for c in rates.population() if c.name=="rc:0")
        for out,rate in (("L",192000),("C",48000)):
            with self.assertRaises(ValueError):
                study.reference_source(case,out,rate)
        with TemporaryDirectory() as t:
            p=Path(t)/"bad.json";p.write_text("{}")
            with self.assertRaisesRegex(ValueError,"exact checkpoint 122"):
                study.prior_map(p)

    def test_conservation_requires_complete_oriented_set(self):
        case=next(c for c in rates.population() if c.name=="rc:0")
        with self.assertRaisesRegex(ValueError,"Incomplete oriented"):
            study.conservation(case,192000,{"impulse":np.zeros(8)},{"C":{}},{"C":{}})
