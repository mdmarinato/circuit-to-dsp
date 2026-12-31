"""Ordered pair mixed-unit scope, guard and real passive observations."""
from pathlib import Path
import shutil
import unittest

from scripts import check_mna_ordered_series as ordered
from scripts import check_mna_series_variants as prior

ROOT=Path(__file__).resolve().parents[1]


class SeriesScopeTests(unittest.TestCase):
    def test_original_weak_damping_guard(self):
        case,order,guard=prior.population()[-1]
        row=ordered.evaluate(case,order,guard)
        self.assertEqual(row["status"],"guarded")
        self.assertNotIn("probes",row)


@unittest.skipUnless((ROOT/"node_modules/.bin/vultc").is_file() and shutil.which("node") and shutil.which("c++"),
                     "Pinned Vult, Node and C++ required")
class SeriesMixedUnitTests(unittest.TestCase):
    def test_real_reference_voltage_and_current(self):
        case,order,guard=prior.population()[0]
        row=ordered.evaluate(case,order,guard)
        self.assertEqual(len(row["probes"]),3)
        for label,probe in row["probes"].items():
            with self.subTest(probe=label):
                self.assertTrue(probe["forms"]["ordered"]["js_passed"])
                self.assertTrue(probe["forms"]["ordered"]["native_passed"])
                self.assertEqual(probe["forms"]["ordered"]["native_limit"],
                                 1e-9 if label.startswith("inductor:") else 1e-7)
