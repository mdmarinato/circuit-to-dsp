"""Authored active-current graph relations; native failures remain explicit."""
from copy import deepcopy
from dataclasses import replace
from pathlib import Path
import shutil
import unittest

from scripts import check_mna_active_conservation as active

ROOT=Path(__file__).resolve().parents[1]


@unittest.skipUnless((ROOT/"node_modules/.bin/vultc").is_file() and shutil.which("node") and shutil.which("c++"),
                     "Pinned Vult, Node and C++ required")
class ActiveConservationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ideal=active.evaluate(active.POPULATION[0])
        cls.finite=active.evaluate(active.POPULATION[3])

    def test_ideal_current_and_input_kcl_and_individual_status(self):
        r=self.ideal
        self.assertIn("voltage_branch:VIN",r["probes"])
        self.assertIn("voltage_branch:O1",r["probes"])
        self.assertTrue(all(t["passed"] for t in r["conservation"].values()),r["conservation"])
        self.assertIn("in",r["conservation"]["reference"]["kcl"])
        self.assertEqual(r["reference_kind"],"finite-gain proxy")

    def test_finite_native_failure_not_hidden_by_reference_conservation(self):
        r=self.finite
        self.assertTrue(r["conservation"]["reference"]["passed"],r["conservation"])
        self.assertTrue(r["conservation"]["js"]["passed"],r["conservation"])
        self.assertTrue(all(p["js_passed"] for p in r["probes"].values()))
        raw=r["probes"]["voltage_branch:Eraw"]
        self.assertFalse(raw["native_passed"])
        self.assertGreater(raw["float32_output_floor"],raw["native_waveform_limit"])
        self.assertEqual(r["status"],"incomplete")

    def test_consistent_current_flip_breaks_input_kcl_and_controlled_output(self):
        points=deepcopy(self.finite["probes"])
        for branch,node in (("voltage_branch:VIN","in"),("voltage_branch:Ebuf","out")):
            with self.subTest(branch=branch):
                bad=deepcopy(points)
                for target in ("reference","js","native"):
                    bad[branch][target]=[[-a,-b] for a,b in bad[branch][target]]
                r=active.conservation(active.POPULATION[3],bad)
                self.assertFalse(r["reference"]["kcl"][node]["passed"])

    def test_wrong_control_gain_breaks_constitutive_relation(self):
        case=active.POPULATION[3]
        parts=tuple(replace(p,value=p.value/2) if p.name=="Eraw" else p for p in case.parts)
        r=active.conservation(replace(case,parts=parts),self.finite["probes"])
        self.assertFalse(r["reference"]["relations"]["voltage_branch:Eraw"]["passed"])
