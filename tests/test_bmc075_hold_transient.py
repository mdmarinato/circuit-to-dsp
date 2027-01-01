"""Conditional isolated RC phases, explicit initial voltages and charge conservation."""
import json
from hashlib import sha256
from collections import Counter
from unittest import TestCase
from scripts.check_bmc075_hold_transient import ROOT,PRIOR,reference


class BMC075HoldTransientTest(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc075-hold-transient-741.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"1dff02618eefb0817d62b2ffc3a82162e304c1831649cb7abec11d3266cb47e0")
        r=json.loads(raw)
        self.assertEqual(r["prior_receipt_sha256"],PRIOR)
        self.assertEqual((r["passes"],r["rate_hz"],r["frames_per_case"]),(20,1000000,4096))
        self.assertEqual(Counter(x["role"]for x in r["rows"]),{"transfer":12,"reset":4,"discharge":4})
        for row in r["rows"]:
            self.assertLessEqual(row["max_error_v"],r["limit_v"])
            if row["role"]=="transfer":
                self.assertLessEqual(row["transfer_sum_charge_voltage_error"],r["limit_v"])
        self.assertFalse(r["actual_switch_phase_timing_qualified"])
        self.assertFalse(r["actual_capacitor_and_12v_ron_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])

    def test_isolated_transfer_charge(self):
        tau,trace=reference("transfer",125.,10.,0.,0.)
        self.assertAlmostEqual(tau,6.25e-6)
        self.assertLess(max(abs(trace[:,0]+trace[:,1]-10.)),1e-12)
