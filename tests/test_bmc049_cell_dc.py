import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc049_cell_dc import ROOT, reference, PRIOR, LIMIT


class BMC049CellDCTest(TestCase):
    def test_reference_endpoints_loading_and_midpoint(self):
        self.assertEqual(reference(0.,0.,5.)[2],-5.)
        self.assertEqual(reference(.5,0.,5.)[2],0.)
        self.assertEqual(reference(1.,0.,5.)[2],5.)
        self.assertLess(abs(reference(0.,10000.,5.)[2]),5.)
        self.assertLess(reference(0.,10000.,5.)[0],reference(1.,10000.,5.)[0])

    def test_actual_pinned_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc049-cell-dc-690.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"1a4dea22fa374dc864ba598259ca9df0207845f1b0c2fb181c8212fc617244fe")
        r=json.loads(raw)
        self.assertEqual(r["prior_receipt_sha256"],PRIOR)
        self.assertEqual((r["passes"],r["cases"]),(45,45))
        self.assertGreater(r["wrong_feedback_error"],2.)
        for row in r["rows"]:
            want=reference(row["electrical_fraction_from_ground"],row["hypothetical_source_resistance_ohm"],row["forced_source_V"])
            self.assertEqual(want,row["ideal"])
            self.assertLessEqual(max(abs(a-b) for a,b in zip(row["measured"],want)),LIMIT)
        self.assertFalse(r["physical_pot_orientation_and_device_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
