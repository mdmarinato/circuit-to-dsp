import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc049_rev1 import ROOT,PRIOR,REV1_SHA,REV1_LINK


class BMC049Rev1Test(TestCase):
    def test_explicit_original_erratum_preserves_revision_separation(self):
        raw=(ROOT/"database/source-revision-audits/bmc049-rev1-erratum-694.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"efbecb93128d8f98f8afbb914d355daf9cfb23a15ebbde820deb5fe218598b89")
        r=json.loads(raw)
        self.assertEqual(r["prior_rev2_receipt_sha256"],PRIOR)
        self.assertEqual(r["rev1_pdf_sha256"],REV1_SHA)
        self.assertEqual(r["original_pdf_annotation_url"],REV1_LINK)
        self.assertEqual((r["rev1_visible_cells"],r["rev2_visible_cells"]),(4,5))
        self.assertEqual((r["rev1_visible_post_cell_inversions_as_drawn"],r["rev2_visible_post_cell_inversions_as_drawn"]),(2,1))
        self.assertTrue(r["rev1_author_explicit_extra_output_inverter_error"])
        self.assertTrue(r["rev1_author_crossed_resistors_and_1k_output_revision"])
        self.assertFalse(r["actual_rev1_board_rework_or_population_qualified"])
        self.assertFalse(r["actual_rev2_knob_polarity_and_expansion_qualified"])
        self.assertEqual(r["rev1_pdf"]["/convert"]["http"],422)
