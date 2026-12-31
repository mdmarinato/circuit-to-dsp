"""Exact oscillator source signal/connector literal gates."""
from hashlib import sha256
import json
from unittest import TestCase
from scripts.check_len_vco2131_topology import ROOT,SSI,FLIP


class LenVCO2131TopologyTests(TestCase):
    def test_original_contact_ledger(self):
        raw=(ROOT/"database/source-revision-audits/len-vco2131-topology-510.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"d8dc24095c64cfb0acd1637a79a8dd7526262821db5806e0e1cebe63d017ce22")
        r=json.loads(raw);c=r["coverage"]
        self.assertEqual((c["components"],c["nets"],c["contacts"],c["declared_unit_contacts"]),(111,87,360,360))
        q={x["ref"]:x for x in r["ledger"]}
        self.assertEqual(q["U4"]["contacts"],{str(k):v for k,v in SSI.items()})
        self.assertEqual(q["U8"]["contacts"],{str(k):v for k,v in FLIP.items()})
        self.assertEqual([(x["matched_pin_count"],len(x["unused_or_one_sided_pins"])) for x in r["declared_connector_pin_comparisons"]],[(7,4),(10,0),(8,3),(5,5)])
        self.assertEqual(r["bandwidth_compensation_value_part_conflict"],{"reference":"R29","display_value":"270R","part_code":"MFR-12FTF52-470R","installed_value_verified":False})
        self.assertEqual(len(r["negative_controls"]),7)
        self.assertTrue(all(x["refused"] for x in r["negative_controls"]))
        self.assertFalse(r["source_certified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
