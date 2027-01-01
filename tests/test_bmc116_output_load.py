"""Output loading is not the author's nominal unloaded pulse amplitude."""
import json
from unittest import TestCase
from scripts.check_bmc116_output_load import ROOT,ref
class BMC116OutputLoadTests(TestCase):
    def test_receipt(self):
        r=json.loads((ROOT/"database/source-revision-audits/bmc116-output-load-1088.json").read_text())
        self.assertEqual((len(r["rows"]),r["passes"]),(30,30))
        for q in r["rows"]:
            w=ref(q["forced_PIC_pad_v"],q["imposed_output_load_ohm"],q["generic_led_forward_v"],q["generic_led_series_ohm"])
            self.assertLessEqual(max(abs(a-b)for a,b in zip(w[:3],q["actual_v"])),r["limit_v"])
            self.assertAlmostEqual(q["actual_led_current_a"],w[3],places=12)
        self.assertAlmostEqual(max(q["output_droop_v"]for q in r["rows"]),2.5)
        self.assertFalse(r["actual_PIC_output_drive_TL074_and_fitted_LED_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
