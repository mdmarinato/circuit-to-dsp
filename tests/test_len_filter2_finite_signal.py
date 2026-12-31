import json
from pathlib import Path
from unittest import TestCase
from scripts.check_len_filter2_finite_signal import FREQS,PROBES,TL074_SHA
ROOT=Path(__file__).resolve().parents[1]
class Filter2FiniteSignalTests(TestCase):
    def test_original_refusal_and_actual_finite_physical_limits(self):
        r=json.loads((ROOT/"database/source-revision-audits/len-filter2-finite-signal-358.json").read_text())
        self.assertEqual(r["model_sha256"],TL074_SHA);self.assertEqual(r["original_attempt"],"original_execution_refused")
        self.assertEqual(tuple(r["frequency_hz"]),FREQS);self.assertEqual(len(r["rows"]),384)
        for p,passed in zip(PROBES,(1536,3072,576,0,0,576,160)):
            rows=[v for config in r["rows"] for v in config["ports"] if v["port"]==p]
            self.assertEqual(sum(v["observed"] for v in rows),3072);self.assertEqual(sum(v["passed"] for v in rows),passed)
            self.assertEqual(sum(len(v["refused_hz"]) for v in rows),3072-passed)
            self.assertTrue(all(len(v["actual_complex_v"])==len(FREQS) for v in rows))
        self.assertFalse(r["original_vendor_model_qualified"]);self.assertFalse(r["whole_circuit_DSP_qualified"]);self.assertEqual(r["physical_fidelity"],"not_run")
