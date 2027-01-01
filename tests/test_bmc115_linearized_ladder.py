"""Source BMC115 cross capacitors must not reuse the parent 100 nF values."""
import json
from unittest import TestCase
import numpy as np
from scripts.check_bmc115_linearized_ladder import ROOT,reference,CAP
class BMC115LinearizedLadderTests(TestCase):
    def test_receipt(self):
        r=json.loads((ROOT/"database/source-revision-audits/bmc115-linearized-ladder-1065.json").read_text())
        self.assertEqual((len(r["rows"]),r["passes"]),(320,320))
        self.assertEqual(CAP,1e-8)
        self.assertGreater(r["parent_same_frequency_mutant_error"],.5)
        self.assertGreater(r["omitted_fourth_cap_mutant_error"],.08)
        self.assertLess(r["parent_tenth_frequency_relation_error"],1e-12)
        for q in r["rows"]:
            want=reference(q["imposed_diode_incremental_resistance_ohm"],q["forced_collector_drive"],q["hypothetical_top_load_ohm"],q["frequency_hz"])
            actual=np.array([complex(*z)for z in q["actual"]])
            self.assertLessEqual(max(abs(actual-want)),r["limit"])
        self.assertFalse(r["actual_diode_bias_current_and_resistance_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
