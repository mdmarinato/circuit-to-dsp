"""Pair coverage and load-dependent LOW refusals across synthetic settled addresses."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc112_bmc113_paired_holdout import ROOT
class BMC112BMC113PairTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc112-bmc113-paired-holdout-1035.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"6797040c86b35b01182f75597b42d5615a05359d3667e7124ae279f58285f7b9")
        r=json.loads(raw)
        self.assertEqual((len(r["rows"]),r["arithmetic_passes"],r["tie_cases"],r["selector_numeric_passes"]),(128,128,16,224))
        self.assertEqual(r["LOW_current_refusals_by_load"],{"10000.0":30,"100000.0":0})
        for l in (10000.,100000.):
            self.assertEqual(len({tuple(q["jack_source_v"])for q in r["rows"]if q["load_ohm"]==l}),64)
        self.assertFalse(r["actual_coupled_hardware_and_clock_timing_qualified"])
