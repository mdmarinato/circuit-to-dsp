"""Original DRC attribution preserves every refusal and unresolved anchor."""
from hashlib import sha256
import json
from unittest import TestCase
from scripts.check_len_vcf_sv_drc_attribution import ROOT,PARTITION_SHA,DRC_SHA

class LenVCFSVDRCAttributionTests(TestCase):
    def test_original_endpoint_attribution(self):
        raw=(ROOT/"database/source-revision-audits/len-vcf-sv-drc-attribution-478.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"fa228757eba461a972a6f9a9b182743444f0385c97d06d32c07258f38bff3fcd")
        r=json.loads(raw)
        self.assertEqual(r["partition_receipt_sha256"],PARTITION_SHA)
        self.assertEqual(r["original_DRC_receipt_sha256"],DRC_SHA)
        self.assertEqual(r["mating_connector_regions"],{"J10":0,"J11":1})
        self.assertEqual(len(r["mating_label_unconnected_items"]),15)
        self.assertEqual(sum(v["both_reported_anchors_in_distinct_outlines"] for v in r["mating_label_unconnected_items"]),14)
        ground=next(v for v in r["mating_label_unconnected_items"] if v["board_label"]=="GND")
        self.assertEqual(ground["endpoint_regions"],[None,None])
        self.assertEqual(r["net_conflict_warnings"],63)
        self.assertEqual(r["unique_label_mismatches"],62)
        self.assertEqual(r["duplicated_warning_contacts"],[["RV7","3"]])
        self.assertEqual(r["field_mismatch_counts"],{"Datasheet":65})
        self.assertEqual(len(r["extra_padless_logos"]),4)
        self.assertEqual({v["ref"] for v in r["original_footprint_type_errors"]},{"H12","H13"})
        self.assertTrue(r["all_original_issues_retained"])
        self.assertFalse(r["copper_certified"])
        self.assertFalse(r["physical_mating_verified"])
        self.assertFalse(r["RT1_installed_verified"])
