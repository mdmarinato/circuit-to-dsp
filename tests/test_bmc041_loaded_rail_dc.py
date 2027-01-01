"""Do not treat the externally supplied rail as the internally forced bias."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc041_loaded_rail_dc import ROOT,oracle,LIMIT

class BMC041LoadedRailDCTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc041-loaded-rail-dc-796.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"b100d2ec00a4fac13f946c9c3348db9b80cd21ffd2180fc449f34c989751c9ab")
        r=json.loads(raw)
        self.assertEqual((r["tested"],r["passes"],r["necessary_rail_refusals"]),(48,48,12))
        for row in r["rows"]:
            want,stage=oracle(row["external_rail_v"],row["electrical_fractions"],row["forced_main_cv_v"],row["imposed_rail_load_each_ohm"])
            inside=min(stage)>want[1] and max(stage)<want[0]
            self.assertEqual(inside,"actual"in row)
            if inside:self.assertLessEqual(max(abs(a-b)for a,b in zip(want,row["actual"])),LIMIT)
            else:self.assertEqual(row["status"],"refused_necessary_internal_rail_bound")
        self.assertGreater(r["near_short_positive_feed_mutant_error_v"],.119)
        self.assertGreater(max(x.get("forced_internal_rail_output_delta_v",0)for x in r["rows"]),.119)
        self.assertFalse(r["whole_circuit_DSP_qualified"])
