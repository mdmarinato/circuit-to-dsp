"""Historical two-channel fold path and conditional original normal."""
from hashlib import sha256
import json
from unittest import TestCase
from scripts.check_len_wavefolder_v1_topology import ROOT

class LenWavefolderV1TopologyTest(TestCase):
    def test_exact_receipt(self):
        raw=(ROOT/"database/source-revision-audits/len-wavefolder-v1-topology-583.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"ecebb090251b95e1c8f5ef7c6a6b0e10d3962a121e6ddb0bd4100707653df078")
        r=json.loads(raw);ledger={x["ref"]:x for x in r["ledger"]}
        self.assertEqual((len(ledger),sum(len(x["contacts"])for x in ledger.values())),(62,206))
        self.assertEqual(ledger["J11"]["contacts"]["14"],"OUT-1")
        self.assertEqual([(x["first_pair"],x["second_pair"])for x in r["two_stage_channel_topology"]],[([1,2],[5,6]),([3,4],[7,8])])
        self.assertEqual(r["input_pot_BOM_taper"],"LIN")
        self.assertTrue(r["conditional_J7_input_normal_OUT1"]);self.assertFalse(r["actual_physical_normal_contacts_verified"])
        self.assertFalse(r["actual_transistor_model_qualified"]);self.assertTrue(all(x["refused"]for x in r["negative_controls"]))
