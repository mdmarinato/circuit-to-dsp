"""Threshold conditions and refused candidate forward domain remain visible."""
import json
from unittest import TestCase
from scripts.check_bmc116_gate_divider import ROOT
class BMC116GateDividerTests(TestCase):
    def test_receipt(self):
        r=json.loads((ROOT/"database/source-revision-audits/bmc116-gate-divider-1083.json").read_text())
        self.assertEqual((len(r["rows"]),r["passes"],r["domain_refusals"]),(60,48,12))
        self.assertEqual((r["candidate_GPIO_high_count"],r["candidate_MCLR_high_count"]),(26,4))
        selected=[q for q in r["rows"]if q["forced_comparator_v"]==11 and q["source_gate_series_ohm"]==220000]
        self.assertEqual(len(selected),3)
        for q in selected:
            self.assertTrue(q["GPIO_high_at_5v"])
            self.assertFalse(q["MCLR_high_at_5v"])
            self.assertLess(q["actual_gate_v"],3.44)
        self.assertFalse(r["actual_TL074_comparator_recovery_diode_and_PIC_config_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
