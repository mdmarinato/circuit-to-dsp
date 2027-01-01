"""Supply paths remain isolated ideal checks, not actual loaded TL074 rails."""
import json
from hashlib import sha256
from unittest import TestCase

from scripts.check_bmc079_rail_filters import ROOT,PRIOR,RAILS,DRIVES,LOADS,FREQS,reference


class BMC079RailFilterTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc079-rail-filters-756.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"6070c47fccc0ce47b5179d80b97676e6fb1cdf525f34c9856a0a1c01049953af")
        r=json.loads(raw)
        self.assertEqual(r["source_review_sha256"],PRIOR)
        self.assertEqual(len(r["rows"]),len(RAILS)*len(DRIVES)*len(LOADS)*len(FREQS))
        self.assertEqual(r["passes"],144)
        for row in r["rows"]:
            want=reference(row["drive"],row["hypothetical_grounded_loads_ohm"],row["frequency_hz"])
            self.assertLessEqual(max(abs(complex(*v)-w)for v,w in zip(row["actual"],want)),r["limit_v_per_v"])
            for drive,actual in zip(row["drive"],row["actual"]):
                if drive==0:self.assertEqual(actual,[0.,0.])
        self.assertGreater(r["omission_errors"]["omit_bulk"],.6)
        self.assertGreater(r["omission_errors"]["omit_bypass"],r["limit_v_per_v"])
        self.assertFalse(r["ground_fill_and_package_coupling_qualified"])
        self.assertFalse(r["real_current_draw_and_regulator_impedance_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
