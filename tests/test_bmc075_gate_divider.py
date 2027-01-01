"""Do not treat nominal gate prose as an exact 5 V hardware result."""
import itertools
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc075_gate_divider import ROOT,PRIOR,DRIVES,LOADS,reference


class BMC075GateDividerTest(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc075-gate-divider-743.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"4b2c5017f7d3b66b89cc000920436e583ebb0d6f9947d116375864ad7655831e")
        r=json.loads(raw)
        self.assertEqual(r["prior_receipt_sha256"],PRIOR)
        self.assertEqual(r["passes"],24)
        self.assertEqual({(x["forced_post_diode_v"],x["hypothetical_external_load_ohm"])for x in r["rows"]},set(itertools.product(DRIVES,LOADS)))
        for row in r["rows"]:
            want=reference(row["forced_post_diode_v"],row["hypothetical_external_load_ohm"])
            self.assertEqual(row["expected"],want)
            self.assertLessEqual(max(abs(a-b)for a,b in zip(row["actual"],want)),r["limit"])
        self.assertAlmostEqual(r["nominal_12v_forced_post_diode_unloaded_output_v"],12*2200/4900)
        self.assertAlmostEqual(r["forced_post_diode_for_5v_open_load_v"],5*4900/2200)
        self.assertGreater(r["wrong_equal_divider_error_v"],.6)
        self.assertFalse(r["exact_5v_gate_qualified"])
        self.assertFalse(r["actual_output_diode_LED_and_comparator_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
