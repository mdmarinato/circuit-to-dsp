"""Original LFO operating-frequency observations distinguished from wideband refusals."""
from hashlib import sha256
import json
from unittest import TestCase
from scripts.check_len_digilfo_output_ac import ROOT,reference

class LenDigiLFOOutputACTest(TestCase):
    def test_exact_receipt(self):
        raw=(ROOT/"database/source-revision-audits/len-digilfo-output-ac-576.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"36065a87721a0157e9b7011b64c6543ab2d155d0362bdbadbbc2c901e0e8f393")
        r=json.loads(raw);self.assertEqual((r["observations"],r["passes"]),(324,207))
        core=[x for x in r["rows"]if x["frequency_hz"]<=220]
        self.assertEqual(len(core),180);self.assertTrue(all(x["pass"]for x in core))
        z=[x for x in r["rows"]if x["zero_target"]];nz=[x for x in r["rows"]if not x["zero_target"]]
        self.assertEqual((len(z),sum(x["pass"]for x in z)),(243,135))
        self.assertEqual((len(nz),sum(x["pass"]for x in nz)),(81,72))
        self.assertGreater(max(x["absolute_error_V"]for x in z),3e-6)
        self.assertFalse(r["actual_DAC_output_impedance_verified"]);self.assertFalse(r["actual_shared_package_coupling_qualified"])
    def test_independent_lane_isolation(self):
        a=reference(10000,(1,0,0),0.0)
        self.assertAlmostEqual(a[1].real,2.5*10/11)
        self.assertEqual((a[0],a[2],a[3]),(0j,0j,0j))
        self.assertLess(abs(reference(10000,(1,0,0),1000)[1]),abs(reference(10000,(1,0,0),100)[1]))
