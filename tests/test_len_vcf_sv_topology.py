"""Exact original literal contact ledger; unresolved physical boundary."""
from hashlib import sha256
import json
from unittest import TestCase
from scripts.check_len_vcf_sv_topology import ROOT,CEM

class LenVCFSVTopologyTests(TestCase):
    def test_original_topology_and_negative_controls(self):
        raw=(ROOT/"database/source-revision-audits/len-vcf-sv-topology-469.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"3e38a9fc8ab036f71171a6098010fad6a248e0475050c53ace25b39052bd2b07")
        d=json.loads(raw)
        self.assertEqual(len(d["ledger"]),83)
        self.assertEqual(sum(len(v["contacts"]) for v in d["ledger"]),229)
        self.assertEqual(d["mating_contact_pairs"],15)
        idx={v["ref"]:v for v in d["ledger"]}
        self.assertEqual(idx["U1"]["contacts"],{str(k):v for k,v in CEM.items()})
        self.assertTrue(d["RT1_board_excluded_connected_in_schematic"])
        self.assertEqual(len(d["negative_controls"]),7)
        self.assertTrue(all(v["refused"] for v in d["negative_controls"]))
        self.assertFalse(d["source_certified"])
        self.assertFalse(d["whole_circuit_DSP_qualified"])
