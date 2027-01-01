"""Do not substitute ideal forced rail outputs for the translated candidate."""
import json
from unittest import TestCase
from scripts.check_bmc069_tl074_static_output import ROOT,TL074_SHA,ref
class BMC069TL074StaticTests(TestCase):
    def test_receipt(self):
        r=json.loads((ROOT/"database/source-revision-audits/bmc069-tl074-static-output-1116.json").read_text())
        self.assertEqual(r["candidate_model_sha256"],TL074_SHA)
        self.assertEqual((len(r["rows"]),r["raw_sign_matches"],r["rail_forced_terminal_matches"],r["rail_forced_terminal_refusals"],r["on_nominal_5v_refusals"]),(72,72,36,36,36))
        for q in r["rows"]:
            v=q["forced_rail_v"] if q["differential_v"]>0 else -q["forced_rail_v"]
            w=ref(v,q["imposed_signal_drop_v"],q["imposed_LED_drop_v"],q["imposed_load_ohm"])[0]
            self.assertAlmostEqual(w,q["rail_forced_terminal_v"])
            self.assertEqual(abs(q["candidate_terminal_v"]-w)<=r["limit_v"],q["rail_forced_terminal_matches"])
        self.assertFalse(r["native_POLY_engine_qualified"])
        self.assertFalse(r["actual_fitted_diode_and_TL074_overload_recovery_shared_package_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
