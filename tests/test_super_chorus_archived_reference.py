"""Independent archived operation order is qualified only for measured fixtures."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_super_chorus_archived_reference import ROOT,FRAMES,PROFILES
class SuperChorusArchivedReferenceTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/super-chorus-archived-reference-810.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"e5b4c3b52c4e93e4e743f74a0698e6da699f15d7541acccab1ad9bd63fa16af2")
        r=json.loads(raw)
        self.assertEqual((r["scalar_comparisons"],r["matches"],r["fully_matching_profiles"]),(518400,518400,4))
        self.assertEqual([tuple(x["profile"])for x in r["rows"]],list(PROFILES))
        for x in r["rows"]:
            self.assertEqual(x["matches_by_probe"],[FRAMES]*8)
            self.assertEqual(x["max_error_by_probe"],[0.]*8)
        self.assertEqual(r["prior_source_ELF_refusals_retained"],208621)
        self.assertEqual(r["prior_mathematical_cyclic_refusals_retained"],10)
        self.assertFalse(r["whole_circuit_DSP_qualified"])
