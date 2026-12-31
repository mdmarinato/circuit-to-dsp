"""Physical-state candidates must retain guards and independent transfer."""
import unittest
import numpy as np

from scripts import check_nominal_rate_fidelity as rates
from scripts import check_oversampled_host_fidelity as direct
from scripts import check_native_polyphase_host as native
from scripts import check_native_physical_state_precision as study


class NativePhysicalStatePrecisionTests(unittest.TestCase):
    def test_all_frozen_transfer_identities_and_state_guards(self):
        cases={case.family:case for case in rates.population() if case.draw==0}
        self.assertEqual(len(native.SPOTS), 15)
        for name,output,rate,mode in native.SPOTS:
            case=cases[name]
            f=rates.frequency_grid(case)
            a,delta,b,c,d=study.physical_state(case,output,rate,mode)
            np.testing.assert_allclose(a,np.eye(len(b))+delta,atol=5e-16,rtol=0.)
            for form in study.FORMS:
                with self.subTest(name=name,output=output,rate=rate,mode=mode,form=form):
                    study.guard(a,delta,b,c,d,form)
                    source=study.candidate_source(case,output,rate,mode,form)
                    self.assertIn(f"{rate} Hz {mode}",source)
            actual=study.state_transfer(a,b,c,d,f,rate)
            expected=rates.discrete(case,output,f,rate,mode)
            self.assertLessEqual(rates.comparison_ratio(actual,expected),1.)

    def test_unstable_or_invalid_guard_refuses(self):
        for form in study.FORMS:
            with self.subTest(form=form), self.assertRaisesRegex(ValueError,"pole exceeds"):
                study.guard(np.array([[1.]]),np.array([[0.]]),np.array([.01]),np.array([1.]),0.,form)
        with self.assertRaises(ValueError):
            study.candidate_source(rates.population()[0],"C",48000,"ordinary","unsafe")

    def test_actual_ordered_candidate_on_high_q_inductor(self):
        case=next(c for c in rates.population() if c.name=="higher_q_rlc:0")
        f,refs,ratios=direct.nominal_reference(case)
        source=rates.diagnostic_source(case,"L",192000,"prewarp")
        impulse=np.zeros(direct.IMPULSE_SAMPLES);impulse[0]=1.
        i,digest=native.js_render(source,impulse,4)
        n,digest2=native.js_render(source,direct.series_nonimpulse_stimulus(),4)
        self.assertEqual(digest,digest2)
        row=study.compare_candidate(case,"L",192000,"prewarp","ordered_two_word",f,refs["L"],ratios["L"],(i,n,digest))
        self.assertEqual(row["status"],"measured")
        self.assertEqual(row["qualification"],"qualified" if row["js_reference_ok"]
                         and row["native_frequency_ok"] and row["native_waveform_ok"] else "refused")
        self.assertLessEqual(row["analytic_polynomial_ratio"],1.)

    def test_prior_report_guard(self):
        from tempfile import TemporaryDirectory
        from pathlib import Path
        with TemporaryDirectory() as tmp:
            p=Path(tmp)/"tampered.json";p.write_text("{}")
            with self.assertRaisesRegex(ValueError,"exact checkpoint"):
                study.prior_map(p)
