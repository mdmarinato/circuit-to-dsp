"""No logic classification is invented for the source 12 V table gap."""
import json
from unittest import TestCase
from scripts.check_bmc071_comparator_logic import ROOT,TL074_SHA
class BMC071ComparatorLogicTests(TestCase):
    def test_receipt(self):
        r=json.loads((ROOT/"database/source-revision-audits/bmc071-comparator-logic-1136.json").read_text())
        self.assertEqual(r["candidate_model_sha256"],TL074_SHA)
        self.assertEqual((len(r["rows"]),r["raw_sign_matches"],r["table_logic_matches"],r["table_logic_refusals"],r["untabulated_12v_cases"]),(36,36,24,0,12))
        for q in r["rows"]:
            if q["forced_supply_rail_v"]==12:
                self.assertEqual(q["candidate_logic_class"],"untabulated_12v")
                self.assertIsNone(q["table_logic_matches_command"])
        self.assertFalse(r["native_POLY_engine_qualified"])
        self.assertFalse(r["actual_diode_IV_CMOS_input_protection_comparator_delay_and_fitted_devices_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
