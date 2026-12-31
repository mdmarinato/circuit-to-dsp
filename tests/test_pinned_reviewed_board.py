import json
from pathlib import Path
from unittest import TestCase
from circuit2dsp.native_pcb_pair import _PINNED_REVIEWED_BOARD_SHA256, compare_pinned_reviewed_schematic_pcb
ROOT=Path(__file__).resolve().parents[1]
class PinnedReviewedBoardTests(TestCase):
    def test_actual_board_partition_and_remaining_refusals(self):
        r=json.loads((ROOT/"database/source-revision-audits/len-pinned-reviewed-board-387.json").read_text())
        by={v["source"]:v for v in r["rows"]}
        for v in by.values():
            self.assertEqual(v["default_refusal"],"Missing or duplicate declared unit pins.")
            self.assertTrue(v["changed_board_control"]["refused"])
        v=by["Switches"]["opt_in"]["result"]
        self.assertEqual(v["pcb_sha256"],_PINNED_REVIEWED_BOARD_SHA256["Switches"])
        self.assertEqual((v["schematic_contacts"],v["pcb_numbered_pad_identities"]),(326,326))
        self.assertTrue(v["connectivity_partition_match"]);self.assertFalse(v["declared_facts_match"])
        self.assertEqual(v["differences"]["unexplained_refs_without_explicit_units"],["H2","H4","H7","H9"])
        self.assertEqual(v["differences"]["unexplained_schematic_refs_without_board_pads"],["H2","H4","H7","H9"])
        self.assertFalse(v["copper_continuity_verified"]);self.assertFalse(v["source_certified"])
        self.assertEqual(by["Filter2"]["opt_in"],{"status":"refused","reason":"Anonymous electrical board pad."})
        self.assertFalse(r["default_gate_changed"]);self.assertEqual(r["physical_fidelity"],"not_run")
    def test_arbitrary_xml_cannot_use_exact_board_path(self):
        raw=b'<export version="E"><design><source>x</source><date>d</date></design></export>'
        with self.assertRaisesRegex(ValueError,"Not an exact pinned reviewed"):
            compare_pinned_reviewed_schematic_pcb(raw,b"board")
