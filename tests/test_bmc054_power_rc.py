"""Original filter branches and conditional load scope."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc054_power_rc import ROOT,PRIOR,PRIOR_SHA,CAP

class BMC054PowerRCTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc054-power-rc-927.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"171402a4651e04ffc626386193a2ae0a3b53a1de307c1d7c8849f2c358b05656")
        r=json.loads(raw)
        self.assertEqual(sha256(PRIOR.read_bytes()).hexdigest(),PRIOR_SHA)
        self.assertEqual((len(r["rows"]),r["passes"]),(108,108))
        self.assertEqual(r["per_rail_total_ideal_cap_f"],CAP)
        self.assertTrue(all(q["other_rail_abs"]<=r["limit_v_per_v"]for q in r["rows"]))
        self.assertFalse(r["actual_dynamic_package_power_and_ground_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
