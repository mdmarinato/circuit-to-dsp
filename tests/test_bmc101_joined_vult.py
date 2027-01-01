"""Compiled fixed FOH scope with both hosts and fixed guards."""
import json
from hashlib import sha256
from unittest import TestCase
import numpy as np
from scripts.check_bmc101_joined_vult import ROOT,render,CASES,JS,CPP

class BMC101JoinedVultTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc101-joined-vult-903.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"7643386fe6d959edcc81e64d2639242a1da704196da2882c87e764500471cc71")
        r=json.loads(raw)
        self.assertEqual((len(r["rows"]),r["js_passes"],r["native_passes"]),(8,8,8))
        self.assertEqual((r["frames_per_case"],r["rate_hz"],r["input_guard_v"]),(4096,48000,3e-5))
        self.assertEqual(r["prior_transient_sha256"],sha256((ROOT/"database/source-revision-audits/bmc101-joined-transient-902.json").read_bytes()).hexdigest())
        self.assertIn(">.00003",JS)
        self.assertIn(">.00003f",CPP)
        with self.assertRaises(ValueError):render(CASES[0],np.asarray([.5]))
        self.assertFalse(r["actual_TL074_hardware_or_plugin_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
