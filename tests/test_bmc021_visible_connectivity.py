"""Visible BMC021 BOM and terminal-role evidence does not certify a PCB."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc021_visible_connectivity import ROOT,R,C,P,D,OP,HEADER,verify

class BMC021VisibleConnectivityTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc021-visible-connectivity-840.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"138bf514d07925c8ff2bc2634e4192e956e49b7bcec635a8d8b5888d5fff6d11")
        r=json.loads(raw)
        self.assertEqual(verify(R,C,P,D,OP,HEADER),136)
        self.assertEqual((r["logical_incidence_including_eurorack"],r["logical_incidence_including_MOTM"]),(146,140))
        self.assertEqual(r["BOM_selected_power_connector_count"],1)
        self.assertFalse(r["second_channel_native_reference_designators_verified"])
        self.assertFalse(r["actual_board_revision_or_physical_continuity_verified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
    def test_mutated_polarities_refused(self):
        d=list(D);n,k,a,b=d[0];d[0]=(n,k,b,a)
        with self.assertRaises(ValueError):verify(R,C,P,tuple(d),OP,HEADER)
        header=dict(HEADER);header["X1-1"]="external_vp"
        with self.assertRaises(ValueError):verify(R,C,P,D,OP,header)
