"""Literal original four-channel Quad VCA source topology and normal map."""
from hashlib import sha256
import json
from unittest import TestCase
from scripts.check_len_vca4_topology import ROOT,SSI,CV_TIPS

class LenVCA4TopologyTests(TestCase):
    def test_exact_original_ledger_and_normals(self):
        raw=(ROOT/"database/source-revision-audits/len-vca4-topology-484.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"3bb461c68e09cd1e8fb03c6f623dff2968c8e40fbb4988807dec3430271eb6a0")
        d=json.loads(raw);idx={v["ref"]:v for v in d["ledger"]}
        self.assertEqual(len(idx),119)
        self.assertEqual(sum(len(v["contacts"]) for v in idx.values()),398)
        self.assertEqual(idx["U2"]["contacts"],{str(k):v for k,v in SSI.items()})
        self.assertEqual(d["cv_normal_chain_tips"],list(CV_TIPS))
        self.assertEqual([v["matched_pin_count"] for v in d["mating_pairs"]],[23,16,4])
        self.assertEqual([len(v["unused_or_one_sided_pins"]) for v in d["mating_pairs"]],[1,8,0])
        self.assertEqual(len(d["negative_controls"]),6)
        self.assertTrue(all(v["refused"] for v in d["negative_controls"]))
        self.assertFalse(d["source_certified"])
        self.assertFalse(d["whole_circuit_DSP_qualified"])
