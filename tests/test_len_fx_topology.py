"""Exact FX topology keeps unintuitive external feedback and supply MPN."""
from hashlib import sha256
import json
from unittest import TestCase
from scripts.check_len_fx_topology import ROOT,ABE

class LenFXTopologyTest(TestCase):
    def test_exact_literal_ledger(self):
        raw=(ROOT/"database/source-revision-audits/len-fx-topology-553.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"679f9020579b9c547f7c023ce9084e2f75e83b07d429c9afdf63038bb599393f")
        r=json.loads(raw);d={x["ref"]:x for x in r["ledger"]}
        self.assertEqual(len(d),66);self.assertEqual(sum(len(x["contacts"])for x in d.values()),206)
        self.assertEqual(d["A1"]["contacts"],{str(k):v for k,v in ABE.items()})
        self.assertEqual(d["R12"]["contacts"],{"1":"ABE-OUT1-","2":"MIX-IN-WET-1"})
        self.assertEqual(d["C12"]["contacts"],{"1":"Net-(U3A--)","2":"MIX-IN-WET-1"})
        self.assertEqual(d["R14"]["contacts"],{"1":"ABE-OUT2-","2":"MIX-IN-WET-2"})
        self.assertEqual(r["nominal_supply_symbol"],"LM7808_TO220")
        self.assertEqual(r["supply_MPN"],"MC7805ACTG");self.assertEqual(r["original_BOM_supply_MPN"],"MC7805ACTG")
        self.assertFalse(r["direct_resistive_DC_feedback_if_external_minus_is_ideal_forced_source"])
        self.assertFalse(r["actual_ABE_output_impedance_verified"])
        self.assertTrue(all(x["refused"]for x in r["negative_controls"]));self.assertFalse(r["whole_circuit_DSP_qualified"])
