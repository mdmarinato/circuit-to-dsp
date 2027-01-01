"""Original reset return and passive threshold, not clock/reset logic timing."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc112_reset_coupling import ROOT,deck
class BMC112ResetCouplingTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc112-reset-coupling-1037.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"83d17d670aa3852f90ed5677a2a47fb0aba25764c359a2a85b5f5929a7d0018e")
        r=json.loads(raw)
        self.assertEqual((len(r["rows"]),r["passes"]),(8,8))
        self.assertAlmostEqual(r["nominal_threshold_v"],12/101)
        self.assertIn("Rreturn coupled 0 100k",deck(0))
        self.assertLess(min(q["max_negative_reset_input_v"]for q in r["rows"]),-4.9)
        self.assertFalse(r["actual_comparator_delay_and_CMOS_reset_pulse_qualified"])
