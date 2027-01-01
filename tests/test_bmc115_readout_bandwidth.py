"""Candidate history can materially change conditional readout response."""
import json
from unittest import TestCase
import numpy as np
from scripts.check_bmc115_readout_bandwidth import ROOT,reference
class BMC115ReadoutBandwidthTests(TestCase):
    def test_receipt(self):
        r=json.loads((ROOT/"database/source-revision-audits/bmc115-readout-bandwidth-1079.json").read_text())
        self.assertEqual((len(r["rows"]),r["passes"]),(192,192))
        self.assertGreater(r["20kHz_candidate_raw_gain_difference_v_per_v"],44)
        for q in r["rows"]:
            w=reference(q["drive"],q["imposed_source_ohm"],q["imposed_loads_ohm"],q["assumed_GBW_Hz"],q["hz"])
            self.assertLessEqual(max(abs(np.array([complex(*z)for z in q["actual"]])-w)),r["limit_v_per_v"])
        self.assertFalse(r["installed_TL084_vendor_model_and_closed_loop_stability_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
