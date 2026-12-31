"""Actual isolated normal-mix diagnostics preserve all original refusals."""
from hashlib import sha256
import json
from unittest import TestCase
from scripts.check_len_vca4_output_normals import ROOT,TL074_SHA,MASKS,FREQS

class LenVCA4OutputNormalsTests(TestCase):
    def test_actual_forced_current_network(self):
        raw=(ROOT/"database/source-revision-audits/len-vca4-output-normals-486.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"289dcaadc97c1444491b188abfb3c29a7e1a0cd9cb123297e0c99e9437ae1049")
        r=json.loads(raw)
        self.assertEqual(r["model_sha256"],TL074_SHA)
        self.assertEqual(len(r["rows"]),len(MASKS)*len(FREQS)*4*4)
        self.assertEqual(sum(v["pass"] for v in r["rows"]),734)
        self.assertEqual(sum(v["zero_target"] and not v["pass"] for v in r["rows"]),12)
        self.assertEqual(sum(not v["zero_target"] and not v["pass"] for v in r["rows"]),22)
        self.assertFalse(r["actual_SSI2164_gain_qualified"])
        self.assertFalse(r["actual_jack_contacts_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
