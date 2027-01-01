"""Independent standard summer observation, not original board qualification."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_cgs304_summer_boundary import ROOT,reference,VECTORS

class CGS304SummerBoundaryTest(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/cgs304-summer-boundary-650.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"b91c11cc5c939ec45cff2991263351714ef6ca1c44b31835e162148dcf20216b")
        r=json.loads(raw)
        self.assertEqual((r["cases"],r["passes"]),(288,288))
        self.assertGreater(r["omitted_input_5_error"],.99)
        self.assertIsNone(r["actual_optional_population"])
        self.assertFalse(r["manufacturer_drawing_redistributed"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])

    def test_signed_standard_superposition(self):
        self.assertLess(reference(VECTORS[0],0.,0.,1000.)[0].real,-.99)
        self.assertEqual(reference(VECTORS[-1],47e-12,1000.,20000.)[0],0.)
