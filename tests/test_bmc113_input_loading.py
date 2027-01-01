"""Ground normal and finite external source resistance kept explicit."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc113_input_loading import ROOT,reference
class BMC113InputLoadingTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc113-input-loading-1026.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"44d0290eb75c11adb73989f6afaff2aa0f664a55ae297cbf68cbe747b3d0fa1d")
        r=json.loads(raw)
        self.assertEqual((len(r["rows"]),r["passes"]),(48,48))
        for q in r["rows"]:
            w=reference(q["external_source_v"],q["connected_input_mask"],q["connected_source_series_ohm"])
            self.assertLessEqual(max(abs(a-b)for a,b in zip(q["actual_v"],w)),r["limit_v"])
            for i,connected in enumerate(q["connected_input_mask"]):
                if not connected:self.assertAlmostEqual(q["actual_v"][i],0.)
        self.assertFalse(r["physical_normal_contacts_fitted_input_impedance_and_full_six_output_qualified"])
