import json
from pathlib import Path
from unittest import TestCase
from scripts.check_len_wavefolder_input_amplifier import FREQS,TL074_SHA
ROOT=Path(__file__).resolve().parents[1]
class WavefolderInputAmplifierTests(TestCase):
    def test_actual_finite_stage_refusals_preserved(self):
        r=json.loads((ROOT/"database/source-revision-audits/len-wavefolder-input-amplifier-351.json").read_text())
        self.assertEqual(r["model_sha256"],TL074_SHA);self.assertEqual(r["original_attempt"],"original_execution_refused")
        self.assertEqual(len(r["rows"]),672);self.assertEqual(tuple(r["frequency_hz"]),FREQS)
        w=[v for v in r["rows"] if v["port"]=="wiper"];b=[v for v in r["rows"] if v["port"]=="BJT_base_drive_observation"]
        self.assertEqual((len(w),len(b)),(336,336));self.assertEqual((sum(v["pass"] for v in w),sum(v["pass"] for v in b)),(336,144))
        self.assertTrue(all(v["ideal_control_max_error_v"]<=2e-7 for v in r["rows"]))
        self.assertFalse(r["BJT_base_load_represented"]);self.assertFalse(r["actual_transistor_model_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"]);self.assertEqual(r["physical_fidelity"],"not_run")
