import json
from pathlib import Path
from unittest import TestCase
from unittest.mock import patch
from scripts.check_len_bus_driver_diode import PDF_SHA,TICKS,forward_graph

ROOT=Path(__file__).resolve().parents[1]

class BusDriverDiodeTests(TestCase):
    def test_official_polarity_and_typical_graph_boundary(self):
        r=json.loads((ROOT/"database/source-revision-audits/len-bus-driver-diode-253.json").read_text())
        self.assertEqual(r["pdf_sha256"],PDF_SHA)
        self.assertEqual(r["datasheet_style1_pin_functions"],{"1":"cathode_band","2":"anode"})
        self.assertEqual(r["original_symbol_pin_functions"],{"1":"K","2":"A"})
        self.assertEqual([v["manufacturer_part"] for v in r["board"]],["MBR150RLG","MBR150RLG"])
        self.assertTrue(all(v["board_pads"]["1"]["shape"]=="rect" and not v["physical_assembly_verified"] for v in r["board"]))
        g=r["typical_graph_observations"]
        self.assertEqual([v["typical_current_a"] for v in g],[i for i,_ in TICKS])
        for v in g:
            lo,hi=v["graph_reading_interval_v"]
            self.assertLess(lo,v["typical_forward_v"])
            self.assertLess(v["typical_forward_v"],hi)
        self.assertTrue(all(a["typical_forward_v"]<b["typical_forward_v"] for a,b in zip(g,g[1:])))
        measured={v["typical_current_a"]:v["typical_forward_v"] for v in g}
        self.assertAlmostEqual(measured[.1],.38577884828757175)
        self.assertAlmostEqual(measured[1.],.6426741403226699)
        self.assertEqual(r["minimum_labeled_graph_current_a"],.02)
        self.assertFalse(r["below_minimum_graph_extrapolated"])
        self.assertFalse(r["exact_vendor_electrical_model_obtained"])
        self.assertFalse(r["actual_power_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
        # The wrong-source guard must work without the optional PDF vector parser.
        with patch.dict("sys.modules", {"fitz": None}):
            with self.assertRaisesRegex(ValueError, "exact reviewed official PDF"):
                forward_graph(__file__)
