"""Literal SSI2140 stage order and exact source contact gates."""
from hashlib import sha256
import json
from unittest import TestCase
from scripts.check_len_vcf4p_topology import ROOT,SSI,STAGES


class LenVCF4PTopologyTests(TestCase):
    def test_exact_source_ledger(self):
        raw=(ROOT/"database/source-revision-audits/len-vcf4p-topology-521.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"d18b1ad42fe63bc398a23db62289a74b56f5ebffb664444a75ed7323b3d77dee")
        r=json.loads(raw);c=r["coverage"]
        self.assertEqual((c["components"],c["nets"],c["contacts"],c["declared_unit_contacts"]),(74,48,198,198))
        self.assertEqual(r["stage_order"],list(STAGES))
        self.assertEqual(r["SSI2140_pin_count"],20)
        q={x["ref"]:x for x in r["ledger"]}
        self.assertEqual(q["U1"]["contacts"],{str(k):v for k,v in SSI.items()})
        self.assertEqual(q["J12"]["contacts"],q["J13"]["contacts"])
        self.assertEqual(r["mating_contact_pairs"],8)
        self.assertEqual(r["source_R31_nominal_ohm"],33000)
        self.assertTrue(r["author_scaling_variation_unresolved"])
        self.assertEqual(len(r["negative_controls"]),7)
        self.assertTrue(all(x["refused"] for x in r["negative_controls"]))
        self.assertFalse(r["source_certified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
