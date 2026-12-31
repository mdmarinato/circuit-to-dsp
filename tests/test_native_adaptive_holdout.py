"""Frozen out-of-sample common-rate and independent reference controls."""
import unittest
from dataclasses import replace
import numpy as np

from scripts import check_native_adaptive_holdout as study
from scripts import check_nominal_rate_fidelity as rates
from scripts import check_native_polyphase_host as native
from scripts import check_polyphase_host_fidelity as poly


class NativeHoldoutTests(unittest.TestCase):
    def test_frozen_population_size_extremes_and_distinctness(self):
        cases=study.population()
        self.assertEqual(len(cases),13)
        self.assertEqual(sum(len(c.outputs) for c in cases),35)
        self.assertEqual(len({c.name for c in cases}),13)
        nominal={(c.resistance,c.inductance,c.capacitance) for c in rates.population()}
        self.assertTrue(all((c.resistance,c.inductance,c.capacitance) not in nominal for c in cases))
        self.assertEqual(sum(c.inductance is None for c in cases),4)
        self.assertLess(next(c.anchor for c in cases if "slow_tail" in c.name),20.)
        self.assertGreater(next(c.anchor for c in cases if "rlc_high_narrow" in c.name),15000.)

    def test_actual_compiled_reference_both_orders_and_prewarp(self):
        if np.finfo(np.longdouble).eps>=np.finfo(float).eps:self.skipTest("extended precision unavailable")
        for name,out,rate,mode in (("holdout_rc_middle:0","R",96000,"prewarp"),("holdout_rlc_high_narrow:0","L",384000,"prewarp")):
            case=next(c for c in study.population() if c.name==name)
            x=np.zeros(1024);x[0]=1.;factor=rate//48000
            source=study.reference_source(case,out,rate,mode)
            s,_=native.js_render(source,x,factor)
            high=poly.interpolate(x,factor)
            d70=study.decimal_trace(high,case,out,rate,mode,70);d90=study.decimal_trace(high,case,out,rate,mode,90)
            np.testing.assert_array_equal(d70,d90)
            d=study.extended_decimate(d70,factor)
            self.assertLessEqual(float(np.max(abs(s-d))),1e-9)
            negative,_=native.js_render(study.reference_source(case,out,rate,mode,perturbed=True),x,factor)
            self.assertGreater(float(np.max(abs(negative-s))),1e-9)

    def test_mutation_uses_original_prewarp_constant(self):
        case=next(c for c in study.population() if c.name=="holdout_rc_middle:0")
        rate=96000;k=rates.mapping_k(case,rate,"prewarp")
        h=1./(k*case.resistance*1.01*case.capacitance)
        mutant=study.reference_source(case,"C",rate,"prewarp",perturbed=True)
        self.assertIn(f"({h:.16e})",mutant)
        changed=rates.mapping_k(replace(case,resistance=case.resistance*1.01),rate,"prewarp")
        self.assertNotEqual(k,changed)

    def test_prediction_refusal_retains_all_outputs(self):
        case=next(c for c in study.population() if c.inductance is not None)
        r=study.measure(case,{"selection":None,"baseline_exact":True},None)
        self.assertEqual(r["status"],"prediction_refused")
        self.assertEqual([o["output"] for o in r["outputs"]],list(case.outputs))
        self.assertFalse(any(o["alternative_qualified"] for o in r["outputs"]))
