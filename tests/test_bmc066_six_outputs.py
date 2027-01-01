"""Simultaneous six output values and raw-normal loading."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc066_six_outputs import ROOT,reference,LOADS,LIMIT

class BMC066SixOutputsTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc066-six-outputs-881.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"503416c249cdd855cc926c1c226df602f97664342e87d2dbf02cb1ca31305c01")
        r=json.loads(raw)
        self.assertEqual((r["passes"],len(r["rows"])),(108,108))
        self.assertLessEqual(max(q["max_error_v"]for q in r["rows"]),LIMIT)
        self.assertGreater(r["incorrect_buffered_normal_error_v"],.37)
        self.assertEqual((r["raw_normal_input_equivalent_ohm"],r["patched_input_equivalent_ohm"]),(50000,100000))
        self.assertFalse(r["actual_jack_and_TL072_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
    def test_normal_loading(self):
        a=reference((True,False),(5.,0.),(10000.,0.),LOADS[0])
        b=reference((True,True),(5.,0.),(10000.,0.),LOADS[0])
        self.assertEqual(a[0],a[1])
        self.assertGreater(b[0],a[0])
        self.assertEqual(b[1],0.)
