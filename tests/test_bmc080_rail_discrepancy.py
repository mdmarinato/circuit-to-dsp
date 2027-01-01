"""Both conflicting rail capacitor values remain separate, without fitted-part inference."""
import json
from hashlib import sha256
from unittest import TestCase

from scripts.check_bmc080_rail_discrepancy import ROOT,PRIOR,BRANCHES,DRIVES,LOADS,FREQS,reference


class BMC080RailDiscrepancyTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc080-rail-discrepancy-762.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"50c91c7ef3804faa548223ac8411ecadd067ec2380106faaf093ba4131c639ae")
        r=json.loads(raw)
        self.assertEqual(r["source_sha256"],PRIOR)
        self.assertEqual(r["bypass_branches_f"],BRANCHES)
        self.assertIsNone(r["actual_fitted_value_f"])
        self.assertEqual(len(r["rows"]),len(BRANCHES)*len(DRIVES)*len(LOADS)*len(FREQS))
        self.assertEqual((r["passes"],r["paired_branch_comparisons"]),(144,72))
        for row in r["rows"]:
            want=reference(row["source_branch"],row["ripple_drive"],row["hypothetical_loads_ohm"],row["frequency_hz"])
            self.assertLessEqual(max(abs(complex(*a)-b)for a,b in zip(row["actual"],want)),r["limit"])
        self.assertGreater(r["max_paired_branch_response_difference"],.004)
        self.assertTrue(r["15v_not_tested"])
        self.assertFalse(r["actual_supply_current_and_capacitor_ESR_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
