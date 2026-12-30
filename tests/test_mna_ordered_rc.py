"""Passive RC ordered pair scope, capacitor orientation and full-state probes."""
from pathlib import Path
import shutil
import unittest

import numpy as np

from scripts import check_mna_ordered_rc as study
from scripts import check_mna_active_conservation as active
from circuit2vult.vultgen.linear_kernel import reduce_independent_storage

ROOT=Path(__file__).resolve().parents[1]
WIDE=np.finfo(np.longdouble).eps<np.finfo(float).eps


class OrderedRcScopeTests(unittest.TestCase):
    def test_population_keeps_independent_capacitors_and_dependent_control(self):
        self.assertEqual(len(study.POPULATION),6)
        for case in study.POPULATION:
            model=active.build(case)
            self.assertEqual(len(model.capacitor_branches),2)
            reduce_independent_storage(model,"out")
        self.assertEqual(study.control()["status"],"guarded")


@unittest.skipUnless(WIDE and (ROOT/"node_modules/.bin/vultc").is_file() and shutil.which("node") and shutil.which("c++"),
                     "Wide reference, pinned Vult, Node and C++ required")
class OrderedRcNativeTests(unittest.TestCase):
    def test_real_reversed_floating_capacitors_and_vin_current(self):
        case=study.POPULATION[3]
        row=study.evaluate(case)
        self.assertEqual(row["ordered_impulse"]["reference_kind"],"explicit passive RC network")
        self.assertEqual(len(row["ordered_impulse"]["probes"]),5)
        self.assertIn("voltage_branch:VIN",row["ordered_impulse"]["probes"])
        self.assertTrue(row["ordered_impulse"]["conservation"]["reference"]["passed"])
        self.assertTrue(all(p["js_passed"] for p in row["ordered_impulse"]["probes"].values()))
        self.assertTrue(all(p["js_passed"] for p in row["nonimpulse"]["probes"].values()))
