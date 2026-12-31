import json
from pathlib import Path
from unittest import TestCase
from unittest.mock import patch
import subprocess
from scripts.check_len_attenuverter_reference_loaded import deck,kcl,observe,OFFSETS,RAILS,CORNERS

ROOT=Path(__file__).resolve().parents[1]

class AttenuverterLoadedReferenceTests(TestCase):
    def test_exact_load_and_independent_kcl(self):
        d=deck("MODEL",12,(.5,.5),0)
        for line in ("R1 supplyp refp 4.7k","R2 supplyn refn 4.7k",
                     "RVT1 refp off1 50000","RVB1 off1 refn 50000",
                     "RLOAD1 off1 0 200k","RLOAD2 off2 0 200k"):
            self.assertIn(line,d)
        current=7/4700-2*5/50000
        v={"refp":5,"refn":-5,"off1":0,"off2":0,
           "vmeasp#branch":current,"vmeasn#branch":current}
        self.assertLess(kcl(12,(.5,.5),v),1e-15)
        v["vmeasp#branch"]+=.001
        self.assertAlmostEqual(kcl(12,(.5,.5),v),.001)
        with self.assertRaises(ValueError):deck("MODEL",18,(.5,.5),0)

    def test_timeout_has_no_observation_or_invented_values(self):
        with patch("subprocess.run",side_effect=subprocess.TimeoutExpired("ngspice",5)):
            self.assertEqual(observe([]),{"status":"refused","reason":"isolated operating point timeout","timeout_s":5})

    def test_measured_receipt_preserves_all_refusals(self):
        r=json.loads((ROOT/"database/source-revision-audits/len-attenuverter-reference-loaded-239.json").read_text())
        self.assertEqual((r["cases"],r["observed"],r["diagnostic_consistent"]),(24,0,0))
        expected={(rail,tuple(q),tol) for rail in RAILS for q in OFFSETS for tol in CORNERS}
        self.assertEqual({(v["rail_v"],tuple(v["offset_fraction"]),v["model_TOL"]) for v in r["results"]},expected)
        for v in r["results"]:
            self.assertEqual(v["observation"],{"status":"refused","reason":"isolated operating point timeout","timeout_s":5})
            self.assertNotIn("max_KCL_error_a",v)
            self.assertFalse(v["diagnostic_consistent"])
        self.assertFalse(r["input_normal_load_included"])
        self.assertFalse(r["actual_reference_in_circuit_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
        self.assertEqual(r["physical_fidelity"],"not_run")
