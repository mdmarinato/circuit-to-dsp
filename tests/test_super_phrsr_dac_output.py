"""Keep strict AC refusals and distinct clock path."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_super_phrsr_dac_output import ROOT,reference

class SuperPHRSRDACOutputTest(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/super-phrsr-dac-output-642.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"7ab8320e431a49830eaf207115139dcc5250c57cf3a0360edc2256761854c957")
        r=json.loads(raw)
        self.assertEqual((r["cases"],r["passes"]),(81,57))
        failures=[v for v in r["rows"]if not v["pass"]]
        self.assertEqual(len(failures),24)
        self.assertEqual({v["visible_path"]for v in failures},{"AOUT","BOUT"})
        self.assertGreater(r["missing_feedback_cap_error_V_per_V"],r["limit"])
        self.assertFalse(r["actual_TL072_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])

    def test_clock_and_signal_are_distinct(self):
        self.assertEqual(reference("CLK",10000,10000)[0],2)
        self.assertLess(abs(reference("AOUT",10000,10000)[0]),1.1)
