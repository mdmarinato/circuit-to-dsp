"""Guard the original equal coupling paths and the common-mode null."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc109_differential_ac import ROOT,reference
class BMC109DifferentialACTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc109-differential-ac-1007.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"65353017e048738c3d58b6d4c94c49ea1ad1250e5d86d34f8342add94272cb2f")
        r=json.loads(raw)
        self.assertEqual((len(r["rows"]),r["passes"]),(48,48))
        for q in r["rows"]:
            w=reference(*q["drive_pair"],q["frequency_hz"])
            self.assertLessEqual(max(abs(complex(*a)-b)for a,b in zip(q["actual"],w)),r["limit_v_per_v"])
        self.assertLess(r["common_mode_null_max"],r["limit_v_per_v"])
        self.assertGreater(r["wrong_cap_common_mode_leak_v_per_v"],.8)
        self.assertFalse(r["actual_collector_impedance_capacitor_bias_and_TL074_qualified"])
