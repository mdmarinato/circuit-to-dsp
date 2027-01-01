"""Preserve unloaded OR node and equality refusals rather than assuming zero."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc079_stay_candidate import ROOT,PRIOR,TL074_SHA


class BMC079StayCandidateTest(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc079-stay-candidate-752.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"5eef85beb3cf585a58b43cca345dc78826e4e05fab1ab3e07fd96cb63e320d4a")
        r=json.loads(raw)
        self.assertEqual((r["prior_receipt_sha256"],r["model_sha256"]),(PRIOR,TL074_SHA))
        self.assertEqual((r["passes"],r["tested"],r["equality_refused"]),(164,168,28))
        refused=[x for x in r["rows"]if x.get("pass_all")is False]
        self.assertEqual(len(refused),4)
        for row in refused:
            self.assertEqual(row["forced_post_diode_rise_v"],0.)
            self.assertEqual(row["forced_post_diode_fall_v"],0.)
            self.assertTrue(row["polarity_pass"])
            self.assertFalse(row["passive_node_pass"])
            self.assertLess(row["actual"][0],-4e-6)
        self.assertLess(r["wrong_comparator_polarity_raw_v"],0.)
        self.assertFalse(r["actual_diode_OR_and_gate_timing_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
