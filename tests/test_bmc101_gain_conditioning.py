"""Retain original gain stamp numeric refusals with equivalent diagnostics."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc101_gain_conditioning import ROOT,PREVIOUS,PREVIOUS_SHA,ALTERNATIVES,alternate

class BMC101GainConditioningTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc101-gain-conditioning-899.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"99cad32518a49747bcf801ac30fe30044fbc880ec88f44defd614d015bc5b7f7")
        r=json.loads(raw)
        self.assertEqual(sha256(PREVIOUS.read_bytes()).hexdigest(),PREVIOUS_SHA)
        self.assertEqual((r["original_passes"],r["original_refusals"]),(94,41))
        self.assertEqual({k:v["passes"]for k,v in r["totals"].items()},
                         {"original":94,"unit_transconductance_buffer":135,"unity_then_gain":135,"split_gain_1e4_1e5":101})
        self.assertEqual(len(r["rows"]),4*135)
        self.assertEqual(r["limit_v_per_v"],1e-7)
        self.assertTrue(r["original_refusals_preserved"])
        self.assertTrue(all(ALTERNATIVES[k] in alternate(.5,1500.,k) for k in ALTERNATIVES))
        self.assertFalse(r["actual_TL074_or_full_path_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
