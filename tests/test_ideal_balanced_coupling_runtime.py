"""Actual ideal coupling Vult observations do not qualify complete hardware."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_ideal_balanced_coupling_runtime import ROOT,source

class IdealBalancedCouplingRuntimeTest(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/ideal-balanced-coupling-runtime-677.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"f119515d68911c5d0fd6fef60899e47c240ada9a94df8d99c5418ac47ca86ee0")
        r=json.loads(raw)
        self.assertEqual((r["cases"],r["passes"],r["scalar_comparisons_per_host"]),(4,4,153600))
        for x in r["rows"]:
            self.assertEqual(sha256(source(x["fixed_hypothetical_differential_load_ohm"]).encode()).hexdigest(),x["source_sha256"])
            self.assertTrue(x["exact_antiphase_outputs"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
    def test_refuse_unknown_condition(self):
        with self.assertRaises(ValueError):source(1234.)
