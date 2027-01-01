"""Finite ideal readout must retain differential and common-mode source cases."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc080_output_stage import ROOT,PRIOR,DRIVES,SOURCES,LOADS,FREQS,reference


class BMC080OutputStageTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc080-output-stage-760.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"f7dc7dff2499bf137d397daf5c77113dd25967accf27d903274c25446d1a3c94")
        r=json.loads(raw)
        self.assertEqual(r["source_sha256"],PRIOR)
        self.assertEqual(len(r["rows"]),len(DRIVES)*len(SOURCES)*len(LOADS)*len(FREQS))
        self.assertEqual(r["passes"],384)
        for row in r["rows"]:
            expected=reference(row["drive"],row["forced_source_ohms"],row["hypothetical_output_load_ohm"],row["frequency_hz"])
            self.assertLessEqual(max(abs(complex(*a)-b)for a,b in zip(row["actual"],expected)),r["voltage_gain_limit"])
            if row["drive"]==[1.,1.] and row["forced_source_ohms"][0]==row["forced_source_ohms"][1]:
                self.assertLess(abs(complex(*row["actual"][2])),1e-7)
        self.assertGreater(r["wrong_feedback_resistor_error"],80.)
        self.assertFalse(r["actual_TL071_saturation_bandwidth_and_output_impedance_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
