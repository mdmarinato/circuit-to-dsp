import json
from pathlib import Path
from unittest import TestCase
from scripts.check_len_switches_resistive_mute_bound import UPPER,SERIES,FREQS,expected
ROOT=Path(__file__).resolve().parents[1]
class SwitchesConditionalMuteBoundTests(TestCase):
    def test_exact_conditional_resistor_screen_not_device(self):
        r=json.loads((ROOT/"database/source-revision-audits/len-switches-resistive-mute-bound-384.json").read_text())
        self.assertEqual(r["explicit_shunt_ohm"],UPPER);self.assertEqual(r["series_ohm"],SERIES)
        self.assertEqual(r["frequencies_hz"],list(FREQS))
        self.assertEqual(r["datasheet_test_condition"],{"VGS_v":0,"VDS_max_v":.1,"on_resistance_max_ohm":12.})
        self.assertAlmostEqual(r["output_gain_v_per_v"],expected(UPPER,UPPER),places=15)
        self.assertEqual({v["case"] for v in r["rows"] if v["pass"]},{"1","2","3","4"})
        self.assertEqual({v["case"] for v in r["rows"] if not v["pass"]},{"wrong_R"})
        self.assertFalse(r["actual_JFET_transfer_qualified"]);self.assertFalse(r["actual_mute_depth_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"]);self.assertEqual(r["physical_fidelity"],"not_run")
