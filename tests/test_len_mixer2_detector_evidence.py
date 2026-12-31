import json
from pathlib import Path
from unittest import TestCase
from scripts.check_len_mixer2_detector_evidence import DIODE_SHA,LED_SHA,file_identity

ROOT=Path(__file__).resolve().parents[1]

class Mixer2DetectorEvidenceTests(TestCase):
    def test_literal_polarity_and_bounded_typical_graphs(self):
        r=json.loads((ROOT/"database/source-revision-audits/len-mixer2-detector-evidence-261.json").read_text())
        self.assertEqual(r["diode_sha256"],DIODE_SHA)
        self.assertEqual(r["led_sha256"],LED_SHA)
        self.assertEqual(r["manufacturer_LED_pin_functions"],{"1":"red_anode","2":"common_cathode","3":"green_anode"})
        self.assertEqual(r["source_symbol_pin_functions"]["1N4148"],{"1":"K","2":"A"})
        self.assertEqual(len(r["original_numbered_pad_observations"]),6)
        self.assertTrue(all(not v["physical_assembly_verified"] for v in r["original_numbered_pad_observations"]))
        d=r["diode_family_typical_low_current_graph"]
        self.assertEqual(len(d),9)
        self.assertAlmostEqual(d[0]["current_a"],1e-6)
        self.assertAlmostEqual(d[-1]["current_a"],100e-6)
        for a in (d,r["led_typical_forward_graph"]["red"],r["led_typical_forward_graph"]["green"]):
            self.assertTrue(all(v["graph_reading_interval_v"][0]<v["typical_forward_v"]<v["graph_reading_interval_v"][1] for v in a))
            self.assertTrue(all(x["typical_forward_v"]<y["typical_forward_v"] for x,y in zip(a,a[1:])))
        self.assertEqual(len(r["led_typical_forward_graph"]["red"]),8)
        self.assertEqual(len(r["led_typical_forward_graph"]["green"]),8)
        self.assertFalse(r["outside_graph_extrapolated"])
        self.assertFalse(r["exact_vendor_electrical_models_obtained"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
        with self.assertRaises(ValueError):file_identity(__file__,DIODE_SHA)
