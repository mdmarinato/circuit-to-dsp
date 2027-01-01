"""Original coupling and optional omitted limiter conditional AC evidence."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc021_output_ac import ROOT,reference,LIMIT

class BMC021OutputAcTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc021-output-ac-845.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"32009126d2ca3cf88db0f2a9233633ec8ccc551b4e6067c0862484fcea34db70")
        r=json.loads(raw)
        self.assertEqual((r["passes"],len(r["rows"])),(72,72))
        self.assertLessEqual(max(q["max_error"]for q in r["rows"]),LIMIT)
        self.assertGreater(r["missing_cap_mutation_error"],1.7)
        self.assertTrue(r["author_optional_limiter_omitted"])
        self.assertFalse(r["actual_amplifier_or_Zener_dynamics_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
    def test_coupling_and_load(self):
        self.assertLess(abs(reference(0.,10000.,1)[1]),abs(reference(0.,10000.,1000)[1]))
        self.assertLess(abs(reference(0.,10000.,1000)[1]),abs(reference(0.,1000000.,1000)[1]))
