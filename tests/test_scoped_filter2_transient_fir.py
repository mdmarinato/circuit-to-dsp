import json
from hashlib import sha256
from pathlib import Path
from unittest import TestCase
from scripts.check_scoped_filter2_transient_fir import PRIOR_SHA
ROOT=Path(__file__).resolve().parents[1]
class Filter2FIRTransientTests(TestCase):
    def test_same_exact_candidate_and_visible_raw_offset(self):
        base=ROOT/"database/source-revision-audits"
        raw=(base/"len-filter2-transient-371.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),PRIOR_SHA)
        prior=json.loads(raw)
        r=json.loads((base/"len-filter2-transient-fir-373.json").read_text())
        self.assertEqual(r["prior_transient_sha256"],PRIOR_SHA)
        self.assertEqual(r["input_sha256"],prior["input_sha256"])
        self.assertEqual(r["high_frames"],r["frames"]*8)
        self.assertEqual(r["high_rate"],r["base_rate"]*8)
        self.assertEqual(len(r["rows"]),2)
        for v,p in zip(r["rows"],prior["rows"]):
            self.assertEqual(v["Q_resistance_fraction"],p["Q_resistance_fraction"])
            for host in ("JS","native"):
                self.assertEqual(v[host+"_trace_sha256"],p[host+"_trace_sha256"])
                m=v[host]
                self.assertTrue(all(x>2e-5 for x in m["raw_peak_error_v"]))
                self.assertTrue(all(x<1e-7 for x in m["baseline_subtracted_peak_error_v"]))
                self.assertTrue(all(x<y for x,y in zip(m["baseline_subtracted_peak_error_v"],p[host]["baseline_subtracted_peak_error_v"])))
        self.assertTrue(r["same_FIR_boundary_not_identical_continuous_reconstruction"])
        self.assertFalse(r["transient_qualified"]);self.assertFalse(r["short_settle_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"]);self.assertEqual(r["physical_fidelity"],"not_run")
