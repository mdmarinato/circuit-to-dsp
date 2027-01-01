"""Source input feed and missing shared bias resistor are material."""
import json
from unittest import TestCase
import numpy as np
from scripts.check_bmc115_input_boundary import ROOT,reference
class BMC115InputBoundaryTests(TestCase):
    def test_receipt(self):
        r=json.loads((ROOT/"database/source-revision-audits/bmc115-input-boundary-1070.json").read_text())
        self.assertEqual((len(r["rows"]),r["passes"]),(128,128))
        self.assertGreater(r["missing_2p2k_return_mutant_error"],.02)
        self.assertGreater(r["max_120k_vs_100k_source_difference_v_per_v"],.0029)
        for q in r["rows"]:
            w=reference(q["feed_ohm"],q["imposed_drive"],q["imposed_base_load_ohm"],q["hz"])
            self.assertLessEqual(max(abs(np.array([complex(*z)for z in q["actual"]])-w)),r["limit_v_per_v"])
        self.assertFalse(r["actual_BJT_input_impedance_and_DC_bias_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
