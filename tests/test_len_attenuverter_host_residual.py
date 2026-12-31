import json
from pathlib import Path
from unittest import TestCase
from scripts.check_len_attenuverter_host_residual import decompose,mapped_frequency

ROOT=Path(__file__).resolve().parents[1]

class AttenuverterResidualTests(TestCase):
    def test_independent_complex_decomposition(self):
        r=decompose(2+3j,1+1j,1.1+.7j,1.12+.69j)
        self.assertLess(r["closure_abs"],1e-14)
        self.assertFalse(r["original_pass"])
        with self.assertRaises(ValueError):decompose(0,1,1,1)
        self.assertAlmostEqual(mapped_frequency(20000),20180.41916203233)

    def test_actual_attribution_preserves_original_refusals(self):
        r=json.loads((ROOT/"database/source-revision-audits/len-attenuverter-host-residual-241.json").read_text())
        self.assertFalse(r["retuned"])
        self.assertEqual({(v["rail_v"],v["nominal_hz"]) for v in r["results"]},
                         {(s,f) for s in (12,15) for f in (1000,15000,20000)})
        for name in ("JS","native"):
            bad=[v for v in r["results"] if not v[name]["original_pass"]]
            self.assertEqual(len(bad),2)
            for v in r["results"]:
                self.assertLess(v[name]["closure_abs"],1e-14)
            for v in bad:
                self.assertEqual(v["nominal_hz"],20000)
                q=v[name]
                self.assertGreater(abs(q["mapping"]["signed_deg"]),.05)
                self.assertLess(abs(q["frozen_analog_fit"]["signed_deg"]),1e-6)
                self.assertLess(abs(q["remaining_host_and_arithmetic"]["signed_deg"]),3e-6)
        self.assertFalse(r["whole_circuit_DSP_qualified"])
        self.assertFalse(r["actual_reference_qualified"])
        self.assertEqual(r["physical_fidelity"],"not_run")
