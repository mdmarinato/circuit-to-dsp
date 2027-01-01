"""Two distinct 1 kΩ output terminals and 100x source readout."""
import json
from unittest import TestCase
import numpy as np
from scripts.check_bmc115_readout import ROOT,reference
class BMC115ReadoutTests(TestCase):
    def test_receipt(self):
        r=json.loads((ROOT/"database/source-revision-audits/bmc115-readout-1067.json").read_text())
        self.assertEqual((len(r["rows"]),r["passes"]),(864,864))
        self.assertGreater(r["parent_gain_mutant_error"],100)
        for q in r["rows"]:
            w=reference(q["drive"],q["forced_source_ohm"],q["imposed_loads_ohm"],q["internal_electrical_fraction"],q["hz"])
            self.assertLessEqual(max(abs(np.array([complex(*z)for z in q["actual"]])-w)),r["limit_v_per_v"])
        self.assertFalse(r["actual_opamp_bandwidth_output_impedance_and_loop_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
    def test_independent_output_loading(self):
        p=reference((1.,-1.),(0.,0.),(1000.,100000.),.5,1000)
        self.assertLess(abs(p[2]),abs(p[3]))
        self.assertAlmostEqual(abs(p[2]/p[1]),.5)
