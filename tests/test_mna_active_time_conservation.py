"""Active temporal checks remain separate from passive and scalar qualification."""
from pathlib import Path
import shutil
import unittest

import numpy as np

from scripts import check_mna_active_conservation as active
from scripts import check_mna_active_time_conservation as study
from scripts import check_mna_active_nonimpulse as nonimpulse
from scripts import check_mna_time_conservation as time
from scripts.check_mna_native_render import series_nonimpulse_stimulus

ROOT=Path(__file__).resolve().parents[1]


class ActiveTemporalScopeTests(unittest.TestCase):
    def test_fixed_population_and_no_partial_trace(self):
        self.assertEqual(sum(study.COUNTS),52)
        self.assertEqual(len(study.COUNTS),len(active.POPULATION))
        with self.assertRaisesRegex(ValueError,"incomplete"):
            study.trace_payload([])

    @unittest.skipUnless(np.finfo(np.longdouble).eps<np.finfo(float).eps,"Wide reference required")
    def test_active_constraints_require_explicit_mode(self):
        case=active.POPULATION[0]
        model=active.build(case)
        u=series_nonimpulse_stimulus()
        full,_=nonimpulse.full_reference(model,u)
        def node(index):return full[:,index-1] if index else np.zeros_like(u)
        probes={}
        def put(label,ref,unit):probes[label]={name:ref for name in ("reference","js","native")}|{"unit":unit}
        for name,index in model.node_map.items():
            if name not in ("0","GND","in"):
                put("node:"+name,node(index),"V/V")
        for b in model.capacitor_branches:
            put("capacitor:"+b.name,node(b.positive)-node(b.negative),"V/V")
        for b in model.voltage_branches:
            put("voltage_branch:"+b.name,full[:,b.row],"A/V")
        with self.assertRaisesRegex(ValueError,"active mode is explicit"):
            time.check_relations(case,u,probes)
        self.assertTrue(time.check_relations(case,u,probes,allow_active=True)["reference"]["passed"])


@unittest.skipUnless(np.finfo(np.longdouble).eps<np.finfo(float).eps
                     and (ROOT/"node_modules/.bin/vultc").is_file()
                     and shutil.which("node") and shutil.which("c++"),
                     "Wide reference, pinned Vult, Node and C++ required")
class ActiveTemporalNativeTests(unittest.TestCase):
    def test_real_finite_inverting_preserves_scalar_refusal_and_detects_controls(self):
        case=active.POPULATION[3]
        row=time.measure(case,active.build(case),allow_active=True)
        self.assertEqual(len(row["probes"]),10)
        self.assertFalse(row["probes"]["node:raw"]["native_passed"])
        self.assertEqual(row["status"],"incomplete")
        self.assertEqual(len(row["controls"]),4)
        self.assertTrue(all(row["controls"].values()),row["controls"])
        self.assertTrue(all(t["passed"] for t in row["relations"].values()),row["relations"])
