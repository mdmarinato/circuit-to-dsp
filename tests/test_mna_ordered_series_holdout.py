"""Prospective mixed-unit denominator and independently derived case."""
from pathlib import Path
import shutil
import unittest

from scripts import check_mna_ordered_series_holdout as holdout
from scripts import check_mna_ordered_series as study
from scripts import check_mna_series_variants as prior

ROOT=Path(__file__).resolve().parents[1]


class ProspectiveSeriesScope(unittest.TestCase):
    def test_new_value_orders_and_denominator(self):
        self.assertEqual(len(holdout.POPULATION),11)
        old={(case.literals,order) for case,order,_ in prior.population()}
        self.assertFalse(any((case.literals,order) in old for case,order,guard in holdout.POPULATION if not guard))
        self.assertEqual(sum(guard for _,_,guard in holdout.POPULATION),1)


@unittest.skipUnless((ROOT/"node_modules/.bin/vultc").is_file() and shutil.which("node") and shutil.which("c++"),
                     "Pinned Vult, Node and C++ required")
class ProspectiveSeriesNative(unittest.TestCase):
    def test_moderately_underdamped_real_mixed_units(self):
        case,order,guard=holdout.POPULATION[0]
        row=study.evaluate(case,order,guard)
        self.assertEqual(len(row["probes"]),3)
        self.assertTrue(all(p["forms"]["ordered"]["js_passed"] for p in row["probes"].values()))
        self.assertTrue(all(p["forms"]["ordered"]["native_passed"] for p in row["probes"].values()))
