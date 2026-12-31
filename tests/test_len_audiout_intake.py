import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from scripts.check_len_audiout_intake import HASHES,pinned

ROOT=Path(__file__).resolve().parents[1]
RECEIPTS=ROOT/"database/source-revision-audits"


class AudioutIntakeTests(TestCase):
    def test_pinned_hierarchy_and_refusal_are_separate(self):
        r=json.loads((RECEIPTS/"len-audiout-intake-281.json").read_text())
        self.assertEqual(r["source_sha256"],HASHES)
        self.assertEqual(r["native_dependencies"]["reachable_file_count"],2)
        self.assertEqual(r["native_dependencies"]["declared_sheet_instances"],2)
        self.assertEqual(r["cad_export_diagnostic"],"")
        c=r["literal_unique_contact_inventory"]
        self.assertEqual((c["components"],c["nets"],c["contacts"],c["declared_unit_contacts"]),(58,47,199,199))
        self.assertEqual(c["declared_missing_from_xml"],[])
        self.assertEqual(r["strict_schematic"]["status"],"observed")
        strict=r["strict_schematic"]["coverage"]
        self.assertEqual(strict["observed_contact_count"],199)
        self.assertEqual(strict["cross_instance_net_count"],20)
        self.assertEqual(strict["pinless_component_refs"],[])
        self.assertEqual(r["strict_board"],{"status":"refused","reason":"Anonymous electrical board pad."})
        self.assertEqual([a["reference"] for a in r["anonymous_board_pads"]],["RV1","RV1","RV2","RV2"])
        self.assertTrue(all(a["type"]=="thru_hole" and not a["net_declaration"] for a in r["anonymous_board_pads"]))
        self.assertFalse(r["source_certified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
        with TemporaryDirectory() as tmp:
            with self.assertRaisesRegex(ValueError,"Missing pinned source"):pinned(tmp)
            for f in HASHES:(Path(tmp)/f).write_text("not original")
            with self.assertRaisesRegex(ValueError,"Pinned source byte identity differs"):pinned(tmp)
