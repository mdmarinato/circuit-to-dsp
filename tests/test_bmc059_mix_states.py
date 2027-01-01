"""All imposed comparator words and both feedback variants."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc059_mix_states import ROOT
class BMC059MixTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc059-mix-states-952.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"4c361a3e711ef795e9a6a6dad0180eb103e1ef217aa6e2926b19a01bbe0251a8")
        r=json.loads(raw)
        self.assertEqual((r["passes"],len(r["rows"])),(256,256))
        for supply,feedback in ((12,47000),(15,62000)):
            rows=[q for q in r["rows"]if q["nominal_supply_v"]==supply]
            self.assertEqual(len({tuple(q["bits_top_to_bottom"])for q in rows}),128)
            self.assertTrue(all(q["feedback_ohm"]==feedback for q in rows))
        self.assertTrue(r["all_imposed_words_not_all_physically_reachable"])
        self.assertFalse(r["actual_comparator_saturation_and_output_drive_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
