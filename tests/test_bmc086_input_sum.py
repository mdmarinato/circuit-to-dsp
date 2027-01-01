"""Direct entry DC response and loaded resonance potentiometer remain explicit."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc086_input_sum import ROOT,PRIOR,FRACTIONS,DRIVES,SOURCES,FREQS,reference


class BMC086InputSumTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc086-input-sum-773.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"2e3bdd7f494ead79998667d57d592511a7eb4db783b2e13228bde9a0a6c302a0")
        r=json.loads(raw)
        self.assertEqual(r["source_sha256"],PRIOR)
        self.assertEqual(len(r["rows"]),len(DRIVES)*len(FRACTIONS)*len(SOURCES)*len(FREQS))
        self.assertEqual((r["passes"],r["dc_passes"]),(384,12))
        for row in r["rows"]:
            want=reference(row["drive"],row["resonance_electrical_fraction"],row["input_source_ohm"],row["frequency_hz"])
            self.assertLessEqual(max(abs(complex(*a)-b)for a,b in zip(row["actual"],want)),r["limit"])
        self.assertAlmostEqual(r["entry_1V_dc_ideal_output_v"],-.2127659544,places=9)
        self.assertGreater(r["missing_feedback_cap_mutant_error"],.16)
        self.assertFalse(r["actual_TL074_and_closed_resonance_loop_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
