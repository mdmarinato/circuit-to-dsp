import json
from pathlib import Path
from unittest import TestCase
from scripts.check_len_switches_finite_input import FREQS,LIMITS,IDLE,MASKS,RS,LOADS
ROOT=Path(__file__).resolve().parents[1]
class SwitchesFiniteInputTests(TestCase):
    def test_actual_complete_population_and_finite_phase_refusals(self):
        r=json.loads((ROOT/"database/source-revision-audits/len-switches-finite-input-382.json").read_text())
        self.assertEqual(r["frequencies_hz"],list(FREQS));self.assertEqual(r["limits_db_deg"],list(LIMITS))
        self.assertEqual(r["idle_limit_v"],IDLE)
        self.assertEqual({(tuple(v["jack_patched"]),v["driven_input"],v["source_ohm"],v["explicit_load_ohm"]) for v in r["rows"]},
                         {(m,d,s,l) for m in MASKS for d in range(1,5) for s in RS for l in LOADS})
        self.assertEqual(len(r["rows"]),256)
        rows=[v for x in r["rows"] for v in x["probes"]]
        for prefix,expected in (("j",1176),("out",588)):
            q=[v for v in rows if v["node"].startswith(prefix) and v["active"]]
            self.assertEqual(sum(v["observed"] for v in q),1176);self.assertEqual(sum(v["passed"] for v in q),expected)
        idle=[v for v in rows if not v["active"]]
        self.assertEqual(sum(v["observed"] for v in idle),9936)
        self.assertEqual(sum(v["passed"] for v in idle),9936)
        self.assertFalse(r["actual_JFET_loading_qualified"]);self.assertFalse(r["whole_circuit_DSP_qualified"])
        self.assertEqual(r["physical_fidelity"],"not_run")
