"""Keep the shared bias path and independent imposed load evidence explicit."""
import json
from hashlib import sha256
from unittest import TestCase

from scripts.check_bmc080_input_resonance_boundary import ROOT,PRIOR,DRIVES,FRACTIONS,LOADS,FREQS,reference


class BMC080InputResonanceBoundaryTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc080-input-resonance-boundary-761.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"caae906732efdf40ef837e704b43730b2e7a3aee52f329f700540bd7daeab377")
        r=json.loads(raw)
        self.assertEqual(r["source_sha256"],PRIOR)
        self.assertEqual(len(r["rows"]),len(DRIVES)*len(FRACTIONS)*len(LOADS)*len(FREQS))
        self.assertEqual(r["passes"],288)
        for row in r["rows"]:
            want=reference(row["drive"],row["resonance_electrical_fraction"],row["hypothetical_base_loads_ohm"],row["frequency_hz"])
            self.assertLessEqual(max(abs(complex(*a)-b)for a,b in zip(row["actual"],want)),r["limit"])
        self.assertGreater(r["missing_bias_capacitor_mutant_error"],.06)
        self.assertFalse(r["actual_BJT_input_impedance_and_resonance_loop_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
