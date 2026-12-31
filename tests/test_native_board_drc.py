"""Keep DRC, schematic-pad comparisons and measured physical validity distinct."""
import json
from pathlib import Path
from unittest import TestCase
from scripts.check_native_board_drc import summarize_drc,run
from tempfile import TemporaryDirectory
from hashlib import sha256
from unittest.mock import patch


class NativeBoardDRCTest(TestCase):
    def test_report_requires_complete_groups_and_consistent_status(self):
        report={"kicad_version":"10.0.8","violations":[],"unconnected_items":[],
                "schematic_parity":[],"ignored_checks":[],
                "included_severities":["warning","error","exclusion"]}
        result=summarize_drc(report,0)
        self.assertFalse(result["copper_certified"])
        self.assertEqual(result["physical_fidelity"],"not_run")
        with self.assertRaises(ValueError):summarize_drc(report,5)
        report["unconnected_items"]=[{"type":"unconnected_items","severity":"error",
                "items":[{"description":"Track [A]"},{"description":"Pad [A]"}]}]
        self.assertEqual(summarize_drc(report,5)["unconnected_reported_same_net_labels"],["A"])
        with self.assertRaises(ValueError):summarize_drc(report,0)
        del report["schematic_parity"]
        with self.assertRaises(ValueError):summarize_drc(report,5)

    def test_missing_child_blocks_before_drc(self):
        with TemporaryDirectory() as tmp:
            root=Path(tmp)
            data={"root.kicad_sch":b'(kicad_sch (sheet (property "Sheetfile" "child.kicad_sch")))',
                  "root.kicad_pcb":b"board","root.kicad_pro":b"project"}
            for name,value in data.items():(root/name).write_bytes(value)
            expected={name:sha256(value).hexdigest() for name,value in data.items()}
            with patch("scripts.check_native_board_drc.subprocess.run") as mock:
                with self.assertRaisesRegex(ValueError,"Referenced child missing"):
                    run(root,"root",expected)
                mock.assert_not_called()

    def test_actual_drc_receipts_and_removed_trace_control(self):
        p=Path(__file__).resolve().parents[1]/"database/source-revision-audits/len-board-drc-189.json"
        a,b=json.loads(p.read_text())["checks"]
        self.assertEqual(a["drc"]["groups"]["unconnected_items"]["count"],13)
        self.assertEqual(a["connector_metadata"]["matching_pin_assignments"],13)
        self.assertTrue(a["connector_metadata"]["same_net_labels_match_reported_unconnected_set"])
        self.assertFalse(a["connector_metadata"]["connector_mating_verified"])
        self.assertEqual(b["drc"]["groups"]["unconnected_items"]["count"],0)
        self.assertTrue(b["pair"]["declared_facts_match"])
        c=b["removed_trace_control"]
        self.assertTrue(c["declared_pad_assignments_still_match"])
        self.assertEqual(c["removed_segments"],1)
        self.assertEqual(c["drc"]["groups"]["unconnected_items"]["count"],1)
        self.assertEqual(c["drc"]["unconnected_reported_same_net_labels"],["Net-(J1-PadT)"])
        for r in (a["drc"],b["drc"],c["drc"]):
            self.assertEqual(r["exit_code"],5)
            self.assertFalse(r["copper_certified"])
