"""Do not replace archived delay coefficient with newer source value."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_super_chorus_arm_controls import ROOT,PROFILES,STEPS
class SuperChorusARMControlTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/super-chorus-arm-controls-808.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"21fa620a568902c47c6cada9a0cff10fe6117ec6c7dcd86c7b9237de74c3ba80")
        r=json.loads(raw)
        self.assertEqual(len(r["rows"]),len(PROFILES)*len(STEPS))
        self.assertEqual((r["ELF_reference_exact_scalars"],r["source_reference_exact_scalars"],r["source_vs_ELF_exact_scalars"]),(216,216,155))
        self.assertEqual(r["source_vs_ELF_delay_mismatches"],42)
        self.assertEqual(r["delay_source_coefficient"],.5)
        self.assertAlmostEqual(r["delay_ELF_coefficient"],.01)
        self.assertGreater(r["max_source_vs_ELF_delay_difference"],.85)
        self.assertFalse(r["source_to_binary_reproducibility_qualified"])
