import json
import math
from pathlib import Path
from unittest import TestCase
from scripts.check_scoped_filter2_transient import FRAMES,DELAY,stimulus
ROOT=Path(__file__).resolve().parents[1]
class Filter2TransientTests(TestCase):
    def test_actual_transient_and_unremoved_offset(self):
        r=json.loads((ROOT/"database/source-revision-audits/len-filter2-transient-371.json").read_text())
        self.assertEqual(r["input_sha256"],"d057ac5bbf00c74578fcc184b64d91cb19abb297debe9d74adbed3222a104004")
        # The actual measured input is pinned. Do not require libm/NumPy sine
        # evaluation to produce bit-identical values on another machine.
        x=stimulus()
        self.assertEqual(x.shape,(FRAMES,2))
        self.assertTrue((x[:128]==0).all() and (x[1408:]==0).all())
        self.assertLessEqual(abs(x).max(),.03)
        self.assertEqual((r["frames"],r["delay_samples"]),(FRAMES,DELAY))
        self.assertEqual({v["Q_resistance_fraction"] for v in r["rows"]},{.2,.8})
        for v in r["rows"]:
            for host in ("JS","native"):
                m=v[host]
                self.assertTrue(all(math.isfinite(n) for k in m for n in m[k]))
                self.assertTrue(all(abs(n)>2e-5 for n in m["reference_initial_v"]))
                self.assertTrue(all(x>y for x,y in zip(m["raw_peak_error_v"],m["baseline_subtracted_peak_error_v"])))
        self.assertFalse(r["transient_qualified"])
        self.assertFalse(r["short_settle_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
        self.assertEqual(r["physical_fidelity"],"not_run")
