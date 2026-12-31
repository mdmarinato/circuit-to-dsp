import json
from pathlib import Path
from unittest import TestCase
from scripts.check_len_switches_finite_output import CASES,FREQS,LIMITS
ROOT=Path(__file__).resolve().parents[1]
class SwitchesFiniteOutputTests(TestCase):
    def test_actual_remote_feedback_and_preserved_ideal_refusals(self):
        r=json.loads((ROOT/"database/source-revision-audits/len-switches-finite-output-383.json").read_text())
        self.assertEqual(r["frequencies_hz"],list(FREQS));self.assertEqual(r["limits_db_deg"],list(LIMITS))
        self.assertEqual({(v["channel"],v["explicit_source_ohm"],v["explicit_load_ohm"]) for v in r["rows"]},set(CASES))
        self.assertEqual(len(r["rows"]),16)
        for node in ("out","raw"):
            rows=[v for x in r["rows"] for v in x["probes"] if v["node"]==node]
            self.assertEqual(sum(v["observed"] for v in rows),96)
            self.assertEqual(sum(v["passed"] for v in rows),48)
        self.assertEqual(r["wrong_feedback_control"],{"refused_points":6,"observed":6})
        self.assertFalse(r["actual_JFET_source_qualified"]);self.assertFalse(r["whole_circuit_DSP_qualified"])
        self.assertEqual(r["physical_fidelity"],"not_run")
