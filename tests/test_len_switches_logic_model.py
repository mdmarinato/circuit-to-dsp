import json
from pathlib import Path
from unittest import TestCase
from scripts.check_len_switches_logic_model import ZIP_SHA,MODEL_SHA,URL
ROOT=Path(__file__).resolve().parents[1]
class SwitchesLogicModelTests(TestCase):
    def test_exact_original_refusal_not_substituted(self):
        r=json.loads((ROOT/"database/source-revision-audits/len-switches-logic-model-378.json").read_text())
        self.assertEqual((r["archive_sha256"],r["model_sha256"],r["manufacturer_url"]),(ZIP_SHA,MODEL_SHA,URL))
        self.assertEqual(r["model_pin_order"],["Data","CLK","CLR","PRE","Q","Q_N","VCC","GND"])
        self.assertEqual(r["source_logic_units"],["U2A","U2B","U4A","U4B"])
        self.assertEqual(r["status"],"original_execution_refused")
        self.assertIsNone(r["observed_trace"])
        self.assertEqual(r["failure"]["diagnostic"],"requested transient output absent")
        self.assertFalse(r["translated_or_substituted"]);self.assertFalse(r["actual_logic_timing_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"]);self.assertEqual(r["physical_fidelity"],"not_run")
