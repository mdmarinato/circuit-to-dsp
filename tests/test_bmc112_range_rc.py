"""Imposed fine-bank response is not regulator or toggle timing."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc112_range_rc import ROOT
class BMC112RangeRCTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc112-range-rc-1042.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"2ea9b787ca10a491e4ad42b757d11b7b342594af0941067afce38d237b16425a")
        r=json.loads(raw)
        self.assertEqual((len(r["rows"]),r["passes"]),(8,8))
        for q in r["rows"]:
            self.assertAlmostEqual(q["tau_seconds"],1e-8/(1/10000+1/q["imposed_load_ohm"]))
            self.assertLessEqual(q["max_error_v"],r["limit_v"])
        self.assertFalse(r["actual_78L05_response_range_switch_and_mux_dynamics_qualified"])
