"""Original visible gain switch and small-signal input path."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc030_preamp_ac import ROOT,reference,LIMIT

class BMC030PreampAcTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc030-preamp-ac-851.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"6faedc802b16945dd16f7745dbbfba88e15ac1eb528d6e8e498d7f53795e64f6")
        r=json.loads(raw)
        self.assertEqual((r["passes"],len(r["rows"])),(480,480))
        self.assertLessEqual(max(q["max_error"]for q in r["rows"]),LIMIT)
        self.assertGreater(r["wrong_switch_mutation_error"],8.)
        self.assertFalse(r["actual_opamp_headroom_and_mechanical_gain_taper_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
    def test_switch_and_gain(self):
        self.assertGreater(abs(reference(True,.1,1000.,10000.,1000)[-1]),abs(reference(False,.1,1000.,10000.,1000)[-1]))
        self.assertGreater(abs(reference(True,1.,1000.,10000.,1000)[-1]),abs(reference(True,0.,1000.,10000.,1000)[-1]))
