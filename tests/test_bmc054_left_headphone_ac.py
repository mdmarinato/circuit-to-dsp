"""Left-only ideal capacitor series AC scope."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc054_left_headphone_ac import ROOT

class BMC054LeftHeadphoneAcTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc054-left-headphone-ac-915.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"0fe48fc748021031d247b09c538d7dfed8a5e33298fadf8a76eee3315ea0b9d4")
        r=json.loads(raw)
        self.assertEqual((len(r["rows"]),r["passes"]),(175,175))
        self.assertEqual(r["equal_ideal_series_capacitance_f"],23.5e-6)
        self.assertTrue(all(q["actual"]==[[0.,0.],[0.,0.],[0.,0.]] for q in r["rows"]if q["electrical_fraction"]==0))
        self.assertFalse(r["right_headphone_volume_contact_net_qualified"])
        self.assertFalse(r["actual_cap_polarity_leakage_and_TL074_drive_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
