"""Prospective new cohort, strict intersection ordering and bounded horizon."""
import unittest
from scripts import plan_native_guard_horizon_holdout as plan
from scripts import check_native_adaptive_holdout as old

class GuardHorizonTests(unittest.TestCase):
    def test_frozen_novel_population(self):
        newer=plan.population();previous=plan.rates.population()+old.population()
        self.assertEqual(len(newer),13)
        self.assertEqual(sum(len(c.outputs) for c in newer),35)
        values=lambda c:(c.resistance,c.inductance,c.capacitance)
        self.assertTrue(set(map(values,newer)).isdisjoint(map(values,previous)))
        self.assertEqual(len(set(map(values,newer))),13)

    def test_horizon_and_cap(self):
        self.assertEqual(plan.horizon(0,1)["selected_samples"],8192)
        self.assertEqual(plan.horizon(.999,4)["selected_samples"],16384)
        self.assertTrue(plan.horizon(.99999,1)["estimate_exceeds_cap"])
        self.assertEqual(plan.horizon(.99999,1)["selected_samples"],32768)
        with self.assertRaises(ValueError):plan.horizon(1,4)
        with self.assertRaises(ValueError):plan.horizon(.5,3)

    def test_first_common_intersection_and_no_fallback(self):
        rows=[]
        for i,(rate,mode) in enumerate(plan.adaptive.PAIRS):
            outputs={o:{"nominal_eligible":i<3,"physical_guard":i==2,
                        "feasible":i==2,"pole_max":.9} for o in ("C","R")}
            rows.append({"rate":rate,"mode":mode,"outputs":outputs,"common_feasible":i==2})
        self.assertEqual(plan.select_feasible(rows,("C","R"))[0],list(plan.adaptive.PAIRS[2]))
        rows[2]["outputs"]["R"]["physical_guard"]=False
        rows[2]["outputs"]["R"]["feasible"]=False;rows[2]["common_feasible"]=False
        self.assertIsNone(plan.select_feasible(rows,("C","R"))[0])
        with self.assertRaises(ValueError):plan.select_feasible(rows[::-1],("C","R"))
