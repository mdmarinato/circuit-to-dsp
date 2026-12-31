import json
from pathlib import Path
from unittest import TestCase
from scripts.check_len_attenuverter_reference import deck,vendor_assets,PDF_SHA,ZIP_SHA,MODEL_SHA

ROOT=Path(__file__).resolve().parents[1]

class AttenuverterReferenceTests(TestCase):
    def test_model_boundary_is_explicit_and_exact_assets_required(self):
        d=deck("MODEL",100e-6,0)
        self.assertIn("XREF ref 0 LM4040_NB5P0 PARAMS: TOL=0",d)
        self.assertEqual(d[-3:],[".temp 25",".op",".end"])
        with self.assertRaises(ValueError):deck("MODEL",0,0)
        with self.assertRaises(ValueError):vendor_assets(__file__,__file__)
    def test_actual_vendor_refusal_and_board_geometry_preserved(self):
        r=json.loads((ROOT/"database/source-revision-audits/len-attenuverter-reference-236.json").read_text())
        self.assertEqual((r["datasheet_sha256"],r["model_archive_sha256"],r["model_member_sha256"]),(PDF_SHA,ZIP_SHA,MODEL_SHA))
        self.assertEqual(r["datasheet_TO92_pin_functions"],{"1":"float_or_anode","2":"cathode","3":"anode"})
        self.assertEqual(len(r["board_reference_geometry"]),2)
        for v in r["board_reference_geometry"]:
            self.assertEqual([p["label"] for p in v["board_pads"]],["","1","2"])
            self.assertIsNone(v["board_pads"][0]["net"])
            self.assertFalse(v["physical_orientation_verified"])
        for k in ("native_attempt","explicit_ps_compatibility_attempt"):
            self.assertEqual(r[k]["status"],"refused")
            self.assertTrue(any("Undefined parameter [if]" in v for v in r[k]["diagnostics"]))
        self.assertIsNone(r["selected_compatibility_mode"])
        self.assertEqual(r["operating_points"],[])
        self.assertFalse(r["actual_reference_in_circuit_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
