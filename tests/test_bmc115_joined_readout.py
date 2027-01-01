"""Readout actually loads the two ladder output nodes in joined experiment."""
import json
from unittest import TestCase
import numpy as np
from scripts.check_bmc115_joined_readout import ROOT,reference
class BMC115JoinedReadoutTests(TestCase):
    def test_receipt(self):
        r=json.loads((ROOT/"database/source-revision-audits/bmc115-joined-readout-1072.json").read_text())
        self.assertEqual((len(r["rows"]),r["passes"],len(r["probes"])),(320,320,13))
        for q in r["rows"]:
            w=reference(q["imposed_diode_resistance_ohm"],q["imposed_collector_drive"],q["imposed_output_loads_ohm"],q["hz"])
            self.assertLessEqual(max(abs(np.array([complex(*z)for z in q["actual"]])-w)),r["limit_v_per_v"])
        self.assertFalse(r["actual_bias_diode_law_and_return_loop_stability_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
