import json
from pathlib import Path
from unittest import TestCase
from scripts.check_len_filter2_joint_finite import FREQS,OUTPUTS,TL074_SHA
ROOT=Path(__file__).resolve().parents[1]
class Filter2JointFiniteTests(TestCase):
    def test_actual_joint_reference_and_ideal_refusals_retained(self):
        r=json.loads((ROOT/"database/source-revision-audits/len-filter2-joint-finite-360.json").read_text())
        self.assertEqual(r["model_sha256"],TL074_SHA);self.assertEqual(r["original_attempt"],"original_execution_refused")
        self.assertEqual(len(r["rows"]),96);self.assertEqual(tuple(r["frequencies_hz"]),FREQS);self.assertEqual(tuple(r["probe_nodes"]),OUTPUTS)
        p=[v for row in r["rows"] for v in row["probes"]]
        totals={k:sum(v[k] for v in p) for k in ("active_observed","active_passed","idle_observed","idle_passed")}
        self.assertEqual(totals,{"active_observed":2940,"active_passed":876,"idle_observed":6468,"idle_passed":6468})
        self.assertEqual(sum(len(v["refused_hz"]) for v in p),2064)
        self.assertFalse(r["whole_circuit_DSP_qualified"]);self.assertFalse(r["original_vendor_model_qualified"])
        self.assertEqual(r["physical_fidelity"],"not_run")
