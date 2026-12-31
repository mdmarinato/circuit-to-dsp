"""Pole-margin and finite-capture controls; no promotion of an original refusal."""
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

from scripts import check_native_holdout_tail as study
from scripts import check_native_adaptive_holdout as holdout
from scripts import check_native_adaptive_rate as adaptive
from scripts import check_oversampled_host_fidelity as direct
from scripts import check_polyphase_host_fidelity as poly


class HoldoutTailTests(unittest.TestCase):
    def test_slow_rc_nominal_and_guard_intersection_refuses(self):
        case=next(c for c in holdout.population() if c.name=="holdout_rc_slow_tail:0")
        plan={"selection":[192000,"ordinary"],"candidates":[
            {"rate":rate,"mode":mode,"outputs":{o:{"eligible":rate>=192000} for o in case.outputs}}
            for rate,mode in adaptive.PAIRS]}
        row=study.feasibility(case,plan)
        self.assertEqual(len(row["candidates"]),8)
        self.assertIsNone(row["first_feasible"])
        picked=next(v for v in row["candidates"] if v["rate"]==192000 and v["mode"]=="ordinary")
        self.assertTrue(all(v["nominal_eligible"] for v in picked["outputs"].values()))
        self.assertTrue(all(not v["physical_guard"] for v in picked["outputs"].values()))

    def test_tail_gate_independent_of_frequency_match(self):
        x=np.zeros(512);x[0]=1.;x[-1]=1e-11
        f=np.array([100.,200.])
        theory=direct.dtft(x,f,direct.BASE_RATE)
        row=study.reference_metrics(x,f,theory)
        self.assertTrue(row["frequency_ok"])
        self.assertFalse(row["tail_ok"])

    def test_raw_sum_and_omission_control(self):
        case=next(c for c in holdout.population() if c.name==study.TAIL_DECKS[0])
        x=np.zeros(512);x[0]=1.;rate=384000
        wire=poly.decimate(poly.interpolate(x,rate//48000),rate//48000)
        traces={o:{label:wire*weight for label in ("J","C","S","N")} for o,weight in zip(case.outputs,(.25,.25,.5))}
        row=study.conservation(case,rate,traces,x)
        self.assertTrue(row["original_qualified"])
        self.assertTrue(row["alternative_qualified"])
        self.assertTrue(all(r["omission_error"]>r["bound"] for r in row["rows"].values()))
        with self.assertRaisesRegex(ValueError,"Incomplete"):
            study.conservation(case,rate,{"C":traces["C"]},x)

    def test_prior_hash_and_exact_horizon(self):
        self.assertEqual(study.SAMPLES,4*direct.IMPULSE_SAMPLES)
        with TemporaryDirectory() as t:
            p=Path(t)/"bad.json";p.write_text("{}")
            with self.assertRaisesRegex(ValueError,"exact checkpoint 133"):
                study.prior_map(p)
