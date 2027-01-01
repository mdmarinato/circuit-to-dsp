"""V2164 family data is not SSI2164, suffix or native numbered-pin proof."""
from hashlib import sha256
import json
from unittest import TestCase
from scripts.check_super_svfs_v2164 import ROOT,DOC_SHA,PINS

class SuperSVFsV2164Test(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/super-svfs-v2164-616.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"f4782ba6f501ff7f26f3869046ce08bf028f970cb40e647b8e6b7fa3f65078eb")
        r=json.loads(raw);self.assertEqual(r["datasheet_sha256"],DOC_SHA)
        self.assertEqual(r["manufacturer_pin_roles"],{str(i):v for i,v in PINS.items()})
        self.assertEqual(r["source_BOM_orderable"],"V2164")
        self.assertEqual(r["manufacturer_stability_RC"]["R_ohm"],500)
        self.assertEqual(r["source_visual_stability_RC"]["R_ohm"],510)
        self.assertTrue(r["wrong_pin_role_control_refused"])
        self.assertFalse(r["source_native_numbered_pin_mapping_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
