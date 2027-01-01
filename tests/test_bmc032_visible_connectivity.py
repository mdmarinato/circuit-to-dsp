"""Original BMC032 visible pin and component role inventory."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc032_visible_connectivity import ROOT,R,C,P,OP,SWITCH,verify

class BMC032VisibleConnectivityTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc032-visible-connectivity-860.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"66ba7a8142c5a888c96d56181056a2adcdffb6dd3d9a2c4bc12b7886c8685054")
        r=json.loads(raw)
        self.assertEqual(verify(R,C,P,OP,SWITCH),88)
        self.assertTrue(r["actual_duplicate_pin_package_membership_unknown"])
        self.assertTrue(r["actual_numbered_header_contact_mapping_unknown"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
    def test_mutated_blend_and_switch_refused(self):
        res=list(R);i=next(i for i,q in enumerate(res)if q[0]=="mix_feedback")
        n,_,a,b=res[i];res[i]=(n,200000,a,b)
        with self.assertRaises(ValueError):verify(tuple(res),C,P,OP,SWITCH)
        sw=dict(SWITCH);sw["S1"],sw["S3"]=sw["S3"],sw["S1"]
        with self.assertRaises(ValueError):verify(R,C,P,OP,sw)
