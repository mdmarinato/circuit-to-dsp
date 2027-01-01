"""Author route does not imply separate firmware availability or redistribution."""
import json
from unittest import TestCase
from scripts.check_bmc116_firmware_boundary import ROOT,ORDER_SHA,timing_rows
class BMC116FirmwareBoundaryTests(TestCase):
    def test_receipt(self):
        r=json.loads((ROOT/"database/source-revision-audits/bmc116-firmware-boundary-1092.json").read_text())
        self.assertEqual(r["author_order_page_sha256"],ORDER_SHA)
        self.assertTrue(r["author_describes_code_email_as_part_of_international_PCB_arrangement"])
        self.assertFalse(r["separate_code_availability_confirmed"])
        self.assertFalse(r["permission_to_redistribute_confirmed"])
        self.assertFalse(r["actual_firmware_replayed"])
        self.assertEqual(r["timing_discriminators"],timing_rows())
        q=timing_rows()[0]
        self.assertEqual((q["nominal_half_period_s"],q["author_timed_window_s"]),(.2,.065))
        self.assertTrue(q["window_shorter_than_one_high_half_period"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
