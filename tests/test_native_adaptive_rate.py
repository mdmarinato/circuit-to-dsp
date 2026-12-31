"""Prospective common rate selection and independent conservation gates."""
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

from scripts import check_native_adaptive_rate as study
from scripts import check_nominal_rate_fidelity as rates
from scripts import check_oversampled_host_fidelity as direct
from scripts import check_polyphase_host_fidelity as poly


class NativeAdaptiveRateTests(unittest.TestCase):
    def test_common_rate_and_ordinary_tie_precede_actual_results(self):
        candidates=[]
        for r,m in study.PAIRS:
            candidates.append({"rate":r,"mode":m,"outputs":{
                "C":{"eligible":r>=192000},"R":{"eligible":r>=48000}}})
        common,scalar=study.select_common(candidates,("C","R"))
        self.assertEqual(common,[192000,"ordinary"])
        self.assertEqual(scalar,{"C":[192000,"ordinary"],"R":[48000,"ordinary"]})
        candidates[4]["outputs"]["C"]["eligible"]=False
        self.assertEqual(study.select_common(candidates,("C","R"))[0],[192000,"prewarp"])
        for c in candidates:c["outputs"]["C"]["eligible"]=False
        self.assertIsNone(study.select_common(candidates,("C","R"))[0])

    def test_incomplete_rate_or_output_population_refuses(self):
        candidates=[{"rate":r,"mode":m,"outputs":{"C":{"eligible":True},"R":{"eligible":True}}} for r,m in study.PAIRS]
        with self.assertRaisesRegex(ValueError,"rate/mapping"):
            study.select_common(candidates[:-1],("C","R"))
        del candidates[0]["outputs"]["R"]
        with self.assertRaisesRegex(ValueError,"oriented output"):
            study.select_common(candidates,("C","R"))

    def test_conservation_uses_raw_aligned_wire_and_missing_output_control(self):
        x=np.zeros(1024);x[0]=1
        for factor in (1,2,4):
            wire=poly.decimate(poly.interpolate(x,factor),factor)
            traces={o:{"impulse":{"native":wire*frac,"original":wire*frac}}
                    for o,frac in (("C",.25),("R",.75))}
            r=study.conservation(traces,{"impulse":x},factor,("C","R"))
            self.assertTrue(r["qualified"])
            self.assertTrue(r["stimuli"]["impulse"]["negative_refused"])
            bad=traces["R"]["impulse"]["native"].copy();bad[10]+=1e-5
            traces["R"]["impulse"]["native"]=bad
            self.assertFalse(study.conservation(traces,{"impulse":x},factor,("C","R"))["qualified"])
        with self.assertRaisesRegex(ValueError,"trace set"):
            study.conservation({"C":traces["C"]},{"impulse":x},1,("C","R"))

    def test_prior_hash_guard(self):
        with TemporaryDirectory() as t:
            p=Path(t)/"wrong.json";p.write_text("{}")
            with self.assertRaisesRegex(ValueError,"exact checkpoint"):
                study.prior_map(p)

    def test_actual_rc_selected_native_control(self):
        case=next(c for c in rates.population() if c.name=="rc:0")
        f,refs,ratios=direct.nominal_reference(case)
        x=np.zeros(direct.IMPULSE_SAMPLES);x[0]=1
        row,traces=study.measure_output(case,"C",192000,"ordinary",f,refs["C"],ratios["C"],
                         {"impulse":x,"nonimpulse":direct.series_nonimpulse_stimulus()})
        self.assertEqual(row["status"],"measured")
        self.assertTrue(row["state"]["qualified"])
        self.assertEqual(direct.trace_hash(traces["impulse"]["native"]),row["result"]["impulse"]["native_sha256"])
        self.assertEqual(row["qualified"],row["result"]["qualification"]=="qualified" and row["result"]["meets_nominal_target"])
