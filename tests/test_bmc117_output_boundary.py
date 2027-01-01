"""Forced output voltage and terminal load do not prove oscillator swing."""
import json
from unittest import TestCase
from scripts.check_bmc117_output_boundary import ROOT,ref
class BMC117OutputBoundaryTests(TestCase):
    def test_receipt(self):
        r=json.loads((ROOT/"database/source-revision-audits/bmc117-output-boundary-1103.json").read_text())
        self.assertEqual((len(r["rows"]),r["passes"],r["nominal_output_refusals"]),(42,42,4))
        for q in r["rows"]:
            w=ref(q["forced_comparator_output_v"],q["imposed_buffer_input_ohm"],q["imposed_output_load_ohm"])
            self.assertLessEqual(max(abs(a-b)for a,b in zip(w,q["actual_v"])),r["limit_v"])
            self.assertEqual(abs(q["actual_v"][-1])>5,q["outside_author_nominal_5v"])
        self.assertFalse(r["actual_amplifier_swing_comparator_timing_and_pic_program_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
