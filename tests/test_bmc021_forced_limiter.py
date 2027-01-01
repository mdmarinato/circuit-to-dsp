"""Forced optional Zener branch, retain exact transition refusal."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc021_forced_limiter import ROOT,oracle,deck,LIMIT

class BMC021ForcedLimiterTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc021-forced-limiter-846.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"f916f63b24308e94735b546b182ee8520eee05c3db74891fc245d1834e7601bb")
        r=json.loads(raw)
        self.assertEqual((r["tested"],r["passes"],r["transition_refusals"]),(54,54,12))
        self.assertLessEqual(max(q.get("error_v",0)for q in r["rows"]),LIMIT)
        self.assertGreater(r["wrong_series_resistor_error_v"],.6)
        self.assertTrue(r["imposed_total_drops_not_device_models"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
    def test_transition_and_branch_current(self):
        self.assertIsNone(oracle(2.9,5.8,10000.))
        with self.assertRaises(ValueError):deck(2.9,5.8,10000.)
        self.assertFalse(oracle(1.,5.8,10000.)[1])
        self.assertGreater(oracle(5.,5.8,10000.)[2],0.)
