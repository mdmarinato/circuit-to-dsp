"""Two distinct dual candidates share pin roles, not electrical equivalence."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc107_candidate_pin_roles import ROOT,SHAS
class BMC107CandidatePinTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc107-candidate-pin-roles-996.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"7a267809857402f9144a6b58aabc0aee0a03e8b9a1a77ef7be18f6ddfd05322b")
        r=json.loads(raw)
        self.assertEqual(r["manufacturer_sha256"],SHAS)
        self.assertEqual((len(r["rows"]),r["matches"]),(30,30))
        for candidate,count in (("TL062",8),("TL022",8),("TL064",14)):
            self.assertEqual({q["pin"]for q in r["rows"]if q["candidate"]==candidate},set(range(1,count+1)))
        self.assertIsNone(r["actual_dual_identity"])
        self.assertFalse(r["electrical_performance_interchangeable_qualified"])
