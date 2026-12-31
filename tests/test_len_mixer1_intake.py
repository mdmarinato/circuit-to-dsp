import json
from pathlib import Path
from unittest import TestCase
from scripts.check_len_mixer1_intake import native_annotation,anonymous_pads,pinned,HASHES

ROOT=Path(__file__).resolve().parents[1]

class Mixer1IntakeTests(TestCase):
    def test_unresolved_symbols_and_anonymous_plated_pads_are_reported(self):
        a=native_annotation(b'(kicad_sch (symbol (property "Reference" "#PWR?")) (symbol (property "Reference" "R1")))')
        self.assertEqual(a["unresolved_reference_properties"],["#PWR?"])
        b=anonymous_pads(b'(kicad_pcb (footprint "pot" (property "Reference" "RV1") (pad "" thru_hole oval) (pad "1" thru_hole circle)))')
        self.assertEqual(b,[{"reference":"RV1","type":"thru_hole","net_declaration":False}])
        with self.assertRaises(ValueError):pinned(ROOT)
    def test_actual_original_intake_remains_blocked(self):
        r=json.loads((ROOT/"database/source-revision-audits/len-mixer1-intake-226.json").read_text())
        self.assertEqual(r["source_sha256"],HASHES)
        self.assertEqual(r["annotation"]["unresolved_reference_properties"],["#PWR?"]*7)
        self.assertIn("annotation errors",r["cad_export_diagnostic"])
        self.assertEqual((r["review_XML"]["components"],r["review_XML"]["nets"],r["review_XML"]["contacts"]),(41,28,129))
        self.assertEqual(r["review_XML"]["declared_unit_contacts"],129)
        self.assertEqual(len(r["anonymous_board_pads"]),8)
        self.assertEqual(r["original_board_comparison_refusal"],"Anonymous electrical board pad.")
        self.assertFalse(r["source_certified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
