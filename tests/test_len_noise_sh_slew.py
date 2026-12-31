"""Fixed resistance qualification is not an angular pot or physical S&H claim."""
from hashlib import sha256
import json,math
from unittest import TestCase
from scripts.check_len_noise_sh_slew import ROOT,reference,deck

class LenNoiseSHSlewTest(TestCase):
    def test_exact_receipt(self):
        raw=(ROOT/"database/source-revision-audits/len-noise-sh-slew-541.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"a256525e1bf2d0cc5be7c6cbdc7a1a21cd90a72fbe193091509e02affe80d756")
        r=json.loads(raw);self.assertEqual((r["observations"],r["passes"]),(288,288))
        self.assertEqual(r["BOM_pot_taper"],"LOG");self.assertEqual(r["fixed_resistances_ohm"],[0,10000,100000,1000000])
        self.assertLess(max(x["absolute_error"]for x in r["rows"]),2e-9)
        self.assertGreater(r["wrong_double_C18_difference"],.31)
        self.assertTrue(r["conditional_same_number_header_mapping"])
        for flag in ("physical_angle_mapping_qualified","actual_pot_end_resistance_qualified","actual_JFET_sample_hold_qualified","external_mating_qualified","whole_circuit_DSP_qualified"):
            self.assertFalse(r[flag])
    def test_closed_form_resistance_sweep_and_endpoint(self):
        at=1/(2*math.pi)
        self.assertAlmostEqual(abs(reference(1000000,100000,at)[1]),1/math.sqrt(2))
        self.assertAlmostEqual(reference(0,10000,60000)[2].real,10/11)
        self.assertGreater(abs(reference(10000,10000,1000)[1]),abs(reference(100000,10000,1000)[1]))
        self.assertIn("Vshort holdbuf slew 0",deck(0,10000))
        self.assertNotIn("Rpot holdbuf slew 0",deck(0,10000))
