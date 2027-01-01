"""Preserve both source threshold readings and direct-node loading."""
import json
from unittest import TestCase
from scripts.check_bmc070_trigger_inputs import ROOT,reference,stimulus
class BMC070TriggerInputTests(TestCase):
    def test_receipt(self):
        r=json.loads((ROOT/"database/source-revision-audits/bmc070-trigger-inputs-1122.json").read_text())
        self.assertEqual((len(r["rows"]),r["passes"],r["source_threshold_alternative_disagreements"]),(30,30,949))
        for q in r["rows"]:
            self.assertLessEqual(q["max_error_v"],r["limit_v"])
            self.assertGreaterEqual(q["above_prose_0_012v_samples"],q["above_drawn_threshold_samples"])
        self.assertFalse(r["actual_unpatched_floating_contacts_source_impedance_and_comparator_timing_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
    def test_direct_ideal_source_controls_shared_node(self):
        x=stimulus(5.)
        both=reference(x,"both",1000.,0.)
        self.assertLess(float(abs(both-.4*x).max()),1e-14)
        self.assertGreater(float(abs(reference(x,"G_only",1000.,None)-both).max()),1.)
