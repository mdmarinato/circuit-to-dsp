import json
from pathlib import Path
from unittest import TestCase
from scripts.check_len_mixer2_intake import HASHES,REVISION,pinned

ROOT=Path(__file__).resolve().parents[1]

class Mixer2IntakeTests(TestCase):
    def test_original_literal_inventory_and_strict_refusal(self):
        r=json.loads((ROOT/"database/source-revision-audits/len-mixer2-intake-256.json").read_text())
        self.assertEqual(r["source_sha256"],HASHES)
        self.assertEqual(r["source_revision"],REVISION)
        self.assertEqual(r["native_dependencies"]["reachable_file_count"],2)
        self.assertEqual(r["cad_export_diagnostic"],"")
        x=r["literal_unique_contact_inventory"]
        self.assertEqual((x["components"],x["nets"],x["contacts"],x["declared_unit_contacts"]),(82,44,226,226))
        self.assertEqual(x["declared_missing_from_xml"],[])
        self.assertEqual(len(r["pinless_components"]),11)
        for name in ("strict_schematic","strict_board"):
            self.assertEqual(r[name],{"status":"refused","reason":"Missing or duplicate declared unit pins."})
        a=r["anonymous_board_pads"]
        self.assertEqual(len(a),20)
        self.assertEqual(sum(v["type"]=="thru_hole" for v in a),16)
        self.assertEqual(sum(v["type"]=="np_thru_hole" for v in a),4)
        self.assertFalse(r["source_certified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
        with self.assertRaises(ValueError):pinned(ROOT)

    def test_original_DRC_never_waived(self):
        r=json.loads((ROOT/"database/source-revision-audits/len-mixer2-drc-256.json").read_text())
        self.assertEqual(r["exit_code"],5)
        self.assertEqual([r["groups"][k]["count"] for k in ("violations","unconnected_items","schematic_parity")],[89,18,114])
        self.assertFalse(r["copper_certified"])
        self.assertEqual(r["physical_fidelity"],"not_run")
