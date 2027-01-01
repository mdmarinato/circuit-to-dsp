"""Original return path with two series capacitors, conditional small-signal."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc030_return_ac import ROOT,reference,LIMIT

class BMC030ReturnAcTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc030-return-ac-852.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"1313fbd58cd44d7af926dd15635e2712460aabd5faa3ea7e152208aaef03c98d")
        r=json.loads(raw)
        self.assertEqual((r["passes"],len(r["rows"])),(360,360))
        self.assertLessEqual(max(q["max_error"]for q in r["rows"]),LIMIT)
        self.assertEqual(r["ideal_series_capacitance_f"],5e-6)
        self.assertGreater(r["second_cap_short_mutation_error"],.3)
        self.assertFalse(r["actual_midpoint_DC_bias_and_leakage_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
    def test_zero_control_and_low_frequency(self):
        self.assertEqual(reference(0.,0.,1000.,20)[-1],0j)
        self.assertLess(abs(reference(1.,1000.,1000.,1)[-1]),abs(reference(1.,1000.,1000.,1000)[-1]))
