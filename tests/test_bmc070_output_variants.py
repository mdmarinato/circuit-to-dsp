"""Do not silently select the wrong supply-specific output resistor."""
import json
from unittest import TestCase
from scripts.check_bmc070_output_variants import ROOT,ref
class BMC070OutputVariantTests(TestCase):
    def test_receipt(self):
        r=json.loads((ROOT/"database/source-revision-audits/bmc070-output-variants-1125.json").read_text())
        self.assertEqual((len(r["rows"]),r["passes"],r["correct_population_cases"],r["correct_population_above_5v"],r["wrong_population_above_5v"]),(96,96,48,12,11))
        for q in r["rows"]:
            w=ref(q["forced_comparator_v"],q["populated_output_series_ohm"],q["imposed_diode_drop_v"],q["output_load_ohm"])
            self.assertLessEqual(max(abs(a-b)for a,b in zip(w,q["actual"])),r["limit"])
        self.assertFalse(r["actual_diode_IV_LED_and_TL074_drive_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
