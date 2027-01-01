"""Explicit contact states and version-specific internal-clock attenuation."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc034_clock_normal import ROOT,REVISIONS,STATES,DRIVES,EXT_R
class BMC034ClockNormalTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc034-clock-normal-962.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"02cdf6183dac4b8acafdd45284c0dc170e817d8a44be64972597ebd731a9e055")
        r=json.loads(raw)
        self.assertEqual((r["passes"],len(r["rows"])),(54,54))
        self.assertEqual(len({(q["revision"],q["imposed_clock_jack_state"],tuple(q["forced_internal_external_v"]),q["imposed_external_source_ohm"])for q in r["rows"]}),len(REVISIONS)*len(STATES)*len(DRIVES)*len(EXT_R))
        self.assertAlmostEqual(r["normal_transfer_revision1_1"],100000/147000)
        self.assertTrue(all(q["actual_v_and_a"][1]==0 for q in r["rows"]if q["imposed_clock_jack_state"]=="open"))
        self.assertFalse(r["actual_jack_physical_pin_assignment_and_switching_transient_qualified"])
        self.assertFalse(r["actual_LF347_oscillator_comparator_input_and_timing_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
