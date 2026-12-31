import json
from pathlib import Path
from unittest import TestCase
from scripts.check_len_wavefolder_output_amplifier import FREQS,TL072_SHA
ROOT=Path(__file__).resolve().parents[1]
class WavefolderOutputAmpTests(TestCase):
    def test_actual_finite_stage_not_ideal_and_no_BJT_model_claim(self):
        r=json.loads((ROOT/"database/source-revision-audits/len-wavefolder-output-amplifier-352.json").read_text())
        self.assertEqual(r["model_sha256"],TL072_SHA);self.assertEqual(r["original_attempt"],"original_execution_refused")
        self.assertEqual(tuple(r["frequency_hz"]),FREQS);self.assertEqual(len(r["rows"]),448)
        for p in ("output_amplifier_raw","coupled_jack_observation"):
            rows=[v for v in r["rows"] if v["port"]==p]
            self.assertEqual(len(rows),224);self.assertEqual(sum(v["pass"] for v in rows),64)
            self.assertTrue(all(v["ideal_control_max_error_v"]<=1e-5 for v in rows))
        self.assertFalse(r["actual_BJT_collector_source_qualified"]);self.assertFalse(r["actual_capacitor_ESR_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"]);self.assertEqual(r["physical_fidelity"],"not_run")
