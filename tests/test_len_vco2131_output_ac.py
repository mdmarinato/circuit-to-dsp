"""Bound actual forced VCO output AC and retained high-frequency refusals."""
from hashlib import sha256
import json
from unittest import TestCase
from scripts.check_len_vco2131_output_ac import ROOT,TL074_SHA,FREQS


class LenVCO2131OutputACTests(TestCase):
    def test_output_AC_audio_and_high_frequency_boundaries(self):
        raw=(ROOT/"database/source-revision-audits/len-vco2131-output-ac-515.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"7f505638e3e19a40f16349aa995a0d9e69a1777f9162c6cb7bdf5c51552e58b5")
        r=json.loads(raw)
        self.assertEqual(r["model_sha256"],TL074_SHA)
        self.assertEqual({v["frequency_hz"] for v in r["rows"]},set(FREQS))
        self.assertEqual((r["observations"],r["passes"],r["audio_observations"],r["audio_passes"]),(120,96,96,96))
        self.assertEqual({v["frequency_hz"] for v in r["rows"] if not v["pass"]},{40000,60000})
        self.assertTrue(all(v["phase_error_deg"]>2 for v in r["rows"] if not v["pass"]))
        self.assertEqual(r["raw_vendor_attempt"],"original_execution_refused")
        self.assertFalse(r["SSI2131_outputs_qualified"])
        self.assertFalse(r["SN74HCS74_output_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
