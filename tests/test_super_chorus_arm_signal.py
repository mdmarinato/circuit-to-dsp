"""Archived actual isolated DSP path must expose original source mismatch."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_super_chorus_arm_signal import ROOT,PROFILES,FRAMES
class SuperChorusARMSignalTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/super-chorus-arm-signal-809.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"f8888fda6684f5cc5850618feb9ea7e1692ac0d016bfd0147c31722cff53d4c6")
        r=json.loads(raw)
        self.assertEqual((r["scalar_comparisons"],r["source_ELF_exact_scalars"],r["source_ELF_refused_scalars"]),(518400,309779,208621))
        self.assertEqual(r["source_ELF_exact_profiles"],0)
        self.assertEqual([tuple(x["profile"])for x in r["rows"]],list(PROFILES))
        self.assertTrue(all(x["ELF_index_wraps"]==1 and x["exact_source_vs_ELF_by_probe"][1]==FRAMES for x in r["rows"]))
        self.assertGreater(max(x["max_abs_source_vs_ELF_by_probe"][0]for x in r["rows"]),526)
        self.assertFalse(r["whole_ELF_main_or_peripherals_executed"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
