"""Replay receipt checks: independent lane drives, electrical fractions, loads."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc053_output_balance import ROOT,DRIVES,FRACTIONS,LOADS
class BMC053OutputBalanceTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc053-output-balance-934.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"4bbf82a696c318a9190353eb3ebe078424e441d40b3f0b1a90cf1bf3026db589")
        r=json.loads(raw)
        self.assertEqual((r["passes"],len(r["rows"])),(75,75))
        self.assertEqual(len({(tuple(q["forced_buffered_lanes_v"]),q["balance_electrical_fraction"],tuple(q["output_loads_ohm"]))for q in r["rows"]}),len(DRIVES)*len(FRACTIONS)*len(LOADS))
        self.assertTrue(all(q["max_error_v"]<=r["limit_v"]for q in r["rows"]))
        self.assertFalse(r["actual_OTA_TL074_output_drive_and_balance_calibration_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
