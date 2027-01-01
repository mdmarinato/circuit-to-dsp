"""Original raw normalization and candidate jack roles remain distinct."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc066_visible_connectivity import ROOT,R,C,IC,JACKS,HEADER,verify

class BMC066VisibleConnectivityTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc066-visible-connectivity-880.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"5f862f0b35dae3e95cae94d411a3b9d7d3b4885c9b70c54e5e2b02ab7c9214aa")
        r=json.loads(raw)
        self.assertEqual(verify(R,C,IC,JACKS,HEADER),70)
        self.assertEqual(r["logical_explicit_unconnected_jack_contacts"],7)
        self.assertEqual(r["vendor_candidate_numbered_roles"],{"3":"sleeve","4":"tip","5":"normally_closed_tip_contact"})
        self.assertTrue(r["author_symbol_numbered_jack_contacts_not_visible"])
        self.assertFalse(r["native_PCB_remap_or_ground_continuity_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
    def test_wrong_normal_refused(self):
        j=dict(JACKS);j["IN2"]={**j["IN2"],"normal":"Buffer1"}
        with self.assertRaises(ValueError):verify(R,C,IC,j,HEADER)
