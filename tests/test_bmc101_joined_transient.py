"""FOH transient scope and no actual diode claim."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc101_joined_transient import ROOT,reference,stimulus,CASES

class BMC101JoinedTransientTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc101-joined-transient-902.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"db7271437939bf2e2d3f728d00b271b9f833644827306c0b663ef65861b5888f")
        r=json.loads(raw)
        self.assertEqual((len(r["rows"]),r["passes"],r["frames_per_case"],r["rate_hz"]),(8,8,4096,48000))
        self.assertEqual(r["limit_v"],2e-5)
        self.assertLess(max(q["peak_v"]for q in r["rows"]),r["imposed_peak_bound_v"])
        self.assertFalse(r["actual_diode_conduction_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
        self.assertEqual(reference(CASES[0],stimulus("pulse")).shape,(4096,4))
        self.assertTrue((reference(CASES[0],stimulus("pulse"))[0]==0).all())
