"""Only raw candidate comparator sign claims, never actual switch thresholds."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc075_tl074_comparator import ROOT,PRIOR,TL074_SHA


class BMC075TL074ComparatorTest(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc075-tl074-comparator-746.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"3e8863a62f73dec04ae13741025b266fbb37e7cb29ee739737d5d482db495e80")
        r=json.loads(raw)
        self.assertEqual((r["prior_receipt_sha256"],r["model_sha256"]),(PRIOR,TL074_SHA))
        self.assertEqual((r["tested"],r["polarity_passes"],r["equal_input_refused"]),(108,108,18))
        for row in r["rows"]:
            if row["status"]=="conditional_candidate":
                self.assertTrue(row["polarity_pass"])
                self.assertEqual(row["actual_raw_output_v"]>0,row["expected_high"])
            else:
                self.assertEqual(row["sense_offset_v"],0.)
                self.assertNotIn("actual_raw_output_v",row)
        self.assertTrue(r["12v_is_extrapolation_diagnostic"])
        self.assertFalse(r["actual_diode_control_pulse_and_CD4066_qualified"])
        self.assertFalse(r["original_POLY_engine_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
