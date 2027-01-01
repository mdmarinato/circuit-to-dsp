"""Preserve drawing and hypothetical BOM subsets as distinct cases."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc053_power_rc import ROOT,POPS
class BMC053PowerTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc053-power-rc-935.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"979e6e7a0de4f53c684f33c37dd33087536520a46502989b5b77f1f7b6fd063f")
        r=json.loads(raw)
        self.assertEqual((r["passes"],len(r["rows"])),(432,432))
        self.assertEqual({tuple(q["bypass_counts"])for q in r["rows"]},set(POPS))
        self.assertEqual(sum(q["source_scope"]=="schematic"for q in r["rows"]),108)
        self.assertTrue(all(q["max_error_v_per_v"]<=r["limit_v_per_v"]for q in r["rows"]))
        self.assertFalse(r["BOM_installed_locations_resolved"])
        self.assertFalse(r["actual_dynamic_package_power_and_ground_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
