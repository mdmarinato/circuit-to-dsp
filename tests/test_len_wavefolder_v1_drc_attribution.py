"""No cross-board excuse for original same-front DRC errors."""
from hashlib import sha256
import json
from unittest import TestCase
from scripts.check_len_wavefolder_v1_drc_attribution import ROOT,P_SHA,D_SHA

class LenWavefolderV1DRCAttributionTest(TestCase):
    def test_exact_receipt(self):
        raw=(ROOT/"database/source-revision-audits/len-wavefolder-v1-drc-attribution-582.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"749c00b5688f15ec9629fa36769fe12baaec1c12686acd00c39f097756e133b0")
        r=json.loads(raw);self.assertEqual(r["prior_board_sha256"],P_SHA);self.assertEqual(r["prior_DRC_sha256"],D_SHA)
        self.assertEqual((r["front_region_unconnected_count"],r["front_region_exact_non_ground_header_pad_pairs"],r["cross_region_GND_report_count"]),(18,14,1))
        self.assertEqual(r["parity_subject_label_match_count"],116);self.assertEqual(r["field_warning_counts"],{"Datasheet":60})
        self.assertTrue(r["repeated_DRC_label_region_multiset_equal"]);self.assertTrue(r["all_original_issues_retained"])
        self.assertFalse(r["actual_front_MCS_trace_connectivity_verified"]);self.assertFalse(r["copper_certified"])
