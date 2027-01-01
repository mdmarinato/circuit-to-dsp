"""All four imposed coupling masks, explicit DC behavior."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc053_input_switches import ROOT,MASKS
class BMC053InputSwitchTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc053-input-switches-932.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"f156eb05f2272b859e37eec131ec8e2cf31dba64446b009e5ee143e7d5f8720e")
        r=json.loads(raw)
        self.assertEqual((len(r["ac_rows"]),r["ac_passes"],len(r["dc_rows"]),r["dc_passes"]),(216,216,24,24))
        self.assertEqual({tuple(q["switches_closed"])for q in r["dc_rows"]},set(MASKS))
        self.assertTrue(all(abs(q["actual"][i])<=r["limit_v_or_v_per_v"]for q in r["dc_rows"]for i in range(2)if not q["switches_closed"][i]))
        self.assertFalse(r["actual_switch_orientation_TL072_and_transients_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
