"""Gate comparator input threshold depends on actual loaded source."""
import json
from unittest import TestCase
from scripts.check_bmc116_gate_threshold import ROOT,reference
class BMC116GateThresholdTests(TestCase):
    def test_receipt(self):
        r=json.loads((ROOT/"database/source-revision-audits/bmc116-gate-threshold-1094.json").read_text())
        self.assertEqual((len(r["rows"]),r["passes"]),(63,63))
        for q in r["rows"]:
            w=reference(q["imposed_v5_v"],q["imposed_input_v"],q["imposed_source_ohm"])
            self.assertLessEqual(max(abs(a-b)for a,b in zip(w,q["actual_v"])),r["limit_v"])
            self.assertEqual(q["ideal_noninverting_decision_high"],q["actual_v"][0]>q["actual_v"][1])
        self.assertAlmostEqual(reference(5.,.5,0.)[1],5/11)
        self.assertFalse(r["actual_comparator_saturation_recovery_and_PIC_gate_pulse_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
