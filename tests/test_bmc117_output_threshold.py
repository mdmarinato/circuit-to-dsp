"""A tie is not a verified real comparator logic level."""
import json
from unittest import TestCase
from scripts.check_bmc117_output_threshold import ROOT,ref,classify
class BMC117OutputThresholdTests(TestCase):
    def test_receipt(self):
        r=json.loads((ROOT/"database/source-revision-audits/bmc117-output-threshold-1106.json").read_text())
        self.assertEqual((len(r["rows"]),r["passes"],r["tie_refusals"],r["above_vdd_refusals"]),(63,63,1,3))
        for q in r["rows"]:
            w=ref(q["forced_vdd_v"],q["imposed_threshold_input_ohm"])
            self.assertLessEqual(abs(q["actual_threshold_v"]-w),r["limit_v"])
            self.assertEqual(classify(q["forced_pic_output_v"],w),q["ideal_decision"])
        self.assertEqual(classify(2.5,2.5),"tie_unknown")
        self.assertFalse(r["actual_TL074_comparator_offset_recovery_and_PIC_output_drive_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
