import json
from pathlib import Path
from unittest import TestCase
from scripts.check_len_switches_logic_compat import MODES,ZIP_SHA,MODEL_SHA
ROOT=Path(__file__).resolve().parents[1]
class SwitchesLogicCompatTests(TestCase):
    def test_original_and_explicit_modes_fail_with_same_missing_code_model(self):
        r=json.loads((ROOT/"database/source-revision-audits/len-switches-logic-compat-380.json").read_text())
        self.assertEqual((r["archive_sha256"],r["model_sha256"]),(ZIP_SHA,MODEL_SHA))
        self.assertEqual([v["mode"] for v in r["results"]],list(MODES))
        self.assertEqual([v["diagnostic_classes"]["model_type_mismatch"] for v in r["results"]],[7,0,0])
        for v in r["results"]:
            self.assertEqual(v["diagnostic_classes"]["missing_code_model_definition"],1)
            self.assertEqual(v["diagnostic_classes"]["circuit_not_parsed"],1)
            self.assertFalse(v["complete_trace"]);self.assertIsNone(v["observed_trace"])
            self.assertFalse(v["model_bytes_changed"]);self.assertFalse(v["timing_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"]);self.assertEqual(r["physical_fidelity"],"not_run")
