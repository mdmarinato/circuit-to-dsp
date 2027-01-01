"""Both documentary capacitor branches and near-endpoint numerical refusals."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc075_input_branch import ROOT,PRIOR,CAPS,reference


class BMC075InputBranchTest(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc075-input-branch-737.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"be46f0b85d6f35f903e6223ea965b722eff29276b354c0fa034ab2af21aa4a3d")
        r=json.loads(raw)
        self.assertEqual(r["prior_receipt_sha256"],PRIOR)
        self.assertEqual(r["caps_f"],list(CAPS))
        self.assertIsNone(r["actual_fitted_cap_f"])
        self.assertEqual((r["passes"],len(r["rows"]),r["grounded_wiper_endpoint_refused"]),(235,256,32))
        refused=[x for x in r["rows"]if not x["pass"]]
        self.assertEqual(len(refused),21)
        self.assertTrue(all(x["fraction"]in(.99,1.)for x in refused))
        self.assertTrue(all(row["within_hypothetical_10v_guard"]for row in r["rows"]))
        for row in r["rows"]:
            want=reference(row["feedback_cap_f"],row["fraction"],row["source_resistance_ohm"],row["frequency_hz"])
            self.assertEqual(complex(*row["expected"]),want)
            err=max(abs(complex(*row["actual_out"])-want),abs(complex(*row["actual_minus"])))
            self.assertEqual(row["pass"],err<=r["limit_v"] and abs(want)<10)
        self.assertGreater(r["alternate_cap_response_difference_v"],.002)
        self.assertFalse(r["actual_taper_and_device_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
        with self.assertRaises(ValueError):reference(100e-12,0.,0.,1000.)
