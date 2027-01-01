"""Conditional visible input/filter/blend/output chain and unique elements."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc032_complete_signal_ac import ROOT,deck,LIMIT

class BMC032CompleteSignalAcTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc032-complete-signal-ac-864.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"914b19bb6e5cab2cc14ded0adc156caa0f682da353559ce898b9e923fd9337fa")
        r=json.loads(raw)
        self.assertEqual((r["passes"],len(r["rows"])),(864,864))
        self.assertLessEqual(max(q["max_error"]for q in r["rows"]),LIMIT)
        self.assertFalse(r["native_graph_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
    def test_combined_deck_unique_component_identity_and_wet_route(self):
        for inv in (False,True):
            text=deck((.01,.01),.5,inv,.5,1000.,10000.)
            names=[line.split()[0].lower()for line in text.splitlines()if line and not line.startswith(".")]
            self.assertEqual(len(names),len(set(names)))
            self.assertIn("Rblendwet "+("invert"if inv else "bp")+" wetend 100k",text)
