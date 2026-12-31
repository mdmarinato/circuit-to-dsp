import json
from pathlib import Path
from unittest import TestCase
from scripts.check_len_switches_mute_rc import R,C,FREQS,LIMIT
ROOT=Path(__file__).resolve().parents[1]
class SwitchesMuteRCTests(TestCase):
    def test_actual_isolated_rc_and_controls(self):
        r=json.loads((ROOT/"database/source-revision-audits/len-switches-mute-rc-376.json").read_text())
        self.assertEqual((r["resistance_ohm"],r["capacitance_f"],r["time_constant_s"]),(R,C,R*C))
        self.assertEqual(r["frequencies_hz"],list(FREQS))
        self.assertEqual(r["limit_v"],LIMIT)
        self.assertEqual({v["case"] for v in r["rows"] if v["pass"]},{"1","2","3","4"})
        self.assertEqual({v["case"] for v in r["rows"] if not v["pass"]},{"wrong_resistance","wrong_capacitance"})
        self.assertTrue(all(len(v["actual_complex_v"])==6 for v in r["rows"]))
        for k in ("actual_PNP_collector_qualified","actual_JFET_gate_load_qualified","click_free_qualified","whole_circuit_DSP_qualified"):
            self.assertFalse(r[k])
        self.assertEqual(r["physical_fidelity"],"not_run")
