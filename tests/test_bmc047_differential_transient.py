"""Time-domain matched coupling boundary, retain actual finite tail."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc047_differential_transient import ROOT,reference,stimulus

class BMC047DifferentialTransientTest(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc047-differential-transient-676.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"75dffc6adaf9c6a9426ada4f1832e21262deceec1a88b9b3d16ce7838b9bb56d")
        r=json.loads(raw)
        self.assertEqual((r["cases"],r["passes"],r["frames_per_case"]),(4,4,19200))
        self.assertGreater(r["single_cap_mutation_max_error_V"],.02)
        self.assertGreater(abs(r["rows"][-1]["last_differential_V"]),.0001)
        self.assertFalse(r["actual_electrolytic_charge_and_driver_slew_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])

    def test_half_circuit(self):
        tau,y=reference(2000.,stimulus())
        self.assertAlmostEqual(tau,1/120)
        self.assertEqual(y[0,2],0.)
        self.assertTrue((y[:,2]==-y[:,3]).all())
