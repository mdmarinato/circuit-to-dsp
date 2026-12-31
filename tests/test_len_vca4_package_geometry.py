"""Original TO92/SOIC breakout geometry, not installed package proof."""
from hashlib import sha256
import json
from unittest import TestCase
from scripts.check_len_vca4_package_geometry import ROOT,PART_SHA,DOC_SHA,PDF_SHA

class LenVCA4PackageGeometryTests(TestCase):
    def test_original_declared_package_geometry(self):
        raw=(ROOT/"database/source-revision-audits/len-vca4-package-geometry-494.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"dcb74fca21d2460311b9b5c6c7c08f297432ddbdb8fd280c339f8658daf31cab")
        r=json.loads(raw)
        self.assertEqual(r["partition_sha256"],PART_SHA)
        self.assertEqual(r["SSI2164_document_sha256"],DOC_SHA)
        self.assertEqual(r["LM4040_document_sha256"],PDF_SHA)
        self.assertEqual(len(r["SSI2164_breakout_pad_pairs"]),16)
        for v in r["SSI2164_breakout_pad_pairs"]:
            self.assertEqual({p["type"] for p in v["pads"]},{"smd","thru_hole"})
            self.assertEqual(len({p["net"] for p in v["pads"]}),1)
        self.assertEqual([v["label"] for v in r["LM4040_board_pads"]],["","1","2"])
        self.assertTrue(r["anonymous_plated_pad_refusal_retained"])
        self.assertFalse(r["installed_orientation_verified"])
        self.assertFalse(r["copper_certified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
