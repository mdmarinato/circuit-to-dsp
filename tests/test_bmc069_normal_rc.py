"""Verify both original RC inputs and explicit normalled loading effects."""
import json
from unittest import TestCase
from scripts.check_bmc069_normal_rc import ROOT,stimulus,reference
class BMC069NormalRCTests(TestCase):
    def test_receipt(self):
        r=json.loads((ROOT/"database/source-revision-audits/bmc069-normal-rc-1111.json").read_text())
        self.assertEqual((len(r["rows"]),r["passes"],r["frames_per_case"]),(24,24,2048))
        for q in r["rows"]:
            self.assertLessEqual(q["max_error_v"],r["limit_v"])
            if q["normalled_IN2"]:
                self.assertEqual(*q["rise_above_threshold_samples"])
                self.assertEqual(*q["fall_below_threshold_samples"])
        rows=[q for q in r["rows"]if q["normalled_IN2"]and q["imposed_amplitude_v"]==5 and q["hold_samples"]==480]
        self.assertEqual([q["rise_above_threshold_samples"][0]for q in rows],[180,182,205])
        self.assertFalse(r["actual_comparator_pulse_width_jack_contacts_and_mutual_source_loading_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
    def test_source_loading_mutation(self):
        x=stimulus(5,480)
        normal=reference(x,10000,True)
        patched=reference(x,10000,False)
        self.assertGreater(float(abs(normal[:,0]-patched[:,0]).max()),.2)
