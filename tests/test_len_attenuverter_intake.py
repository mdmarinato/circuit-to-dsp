import json
from pathlib import Path
from unittest import TestCase
from scripts.check_len_attenuverter_intake import pinned,HASHES

ROOT=Path(__file__).resolve().parents[1]

class AttenuverterIntakeTests(TestCase):
    def test_pinned_actual_hierarchy_and_board_refusal(self):
        r=json.loads((ROOT/"database/source-revision-audits/len-attenuverter-intake-227.json").read_text())
        self.assertEqual(r["source_sha256"],HASHES)
        self.assertEqual(r["native_dependencies"]["reachable_file_count"],2)
        c=r["coverage"]
        self.assertEqual((c["sheet_count"],c["components"],c["net_count"],c["observed_contact_count"]),(2,47,32,160))
        self.assertTrue(c["all_declared_contacts_represented"])
        self.assertEqual(c["pinless_component_refs"],["A1"])
        self.assertEqual(r["cad_export_diagnostic"],"")
        self.assertEqual(len(r["anonymous_board_pads"]),10)
        self.assertEqual({v["reference"] for v in r["anonymous_board_pads"]},{"RV1","RV2","RV3","RV4","U3","U4"})
        self.assertTrue(all(v["type"]=="thru_hole" and not v["net_declaration"] for v in r["anonymous_board_pads"]))
        self.assertEqual(r["board_comparison_refusal"],"Anonymous electrical board pad.")
        self.assertFalse(r["source_certified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
        with self.assertRaises(ValueError):pinned(ROOT)
