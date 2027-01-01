"""All imposed phases covered without claiming comparator reachability."""
import itertools
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc075_hold_phase_matrix import ROOT,PRIOR,MASKS,RON,SMOOTH,reference


class BMC075HoldPhaseMatrixTest(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc075-hold-phase-matrix-745.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"9ec25be4d29727b0135ca9cfbf81031e7c4657af5b7a9c2a5de1122eaa576827")
        r=json.loads(raw)
        self.assertEqual(r["prior_receipt_sha256"],PRIOR)
        self.assertEqual(r["passes"],32)
        self.assertEqual({(tuple(x["forced_transfer_reset_discharge_mask"]),x["hypothetical_ron_ohm"],x["hypothetical_smooth_ohm"])for x in r["rows"]},
                         set(itertools.product(MASKS,RON,SMOOTH)))
        for row in r["rows"]:
            want=reference(row["forced_transfer_reset_discharge_mask"],row["hypothetical_ron_ohm"],row["hypothetical_smooth_ohm"])
            self.assertLessEqual(abs(row["final_held_v"]-want[-1,0]),r["limit_v"])
            self.assertLessEqual(abs(row["final_output_v"]-want[-1,1]),r["limit_v"])
            self.assertLessEqual(row["max_error_v"],r["limit_v"])
        self.assertGreater(r["always_discharge_mutant_error_v"],4.)
        self.assertFalse(r["actual_reachable_switch_masks_qualified"])
        self.assertFalse(r["actual_comparator_and_switch_timing_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
