"""Separate supply ports and both capacitor populations without claiming regulator PSRR."""
import json
from unittest import TestCase
from scripts.check_bmc072_rail_variants import ROOT,ref
class BMC072RailVariantTests(TestCase):
    def test_receipt(self):
        r=json.loads((ROOT/"database/source-revision-audits/bmc072-rail-variants-1150.json").read_text())
        self.assertEqual((len(r["rows"]),r["passes"]),(252,252))
        for q in r["rows"]:
            p=q["driven_port"]
            w=ref(q["hz"],10 if p==0 else q["imposed_regulator_out_series_ohm"],
                  1e-5 if p==0 else 1e-5+2*q["source_ceramic_f_each"],q["imposed_load_ohm"])
            self.assertLessEqual(abs(complex(*q["actual"])-w),r["limit"])
            self.assertLessEqual(q["isolated_other_port_abs"],r["limit"])
        self.assertFalse(r["actual_regulator_psrr_output_impedance_supply_current_and_cap_ESR_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
