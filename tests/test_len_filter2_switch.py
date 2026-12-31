import json
from pathlib import Path
from unittest import TestCase
from scripts.check_len_filter2_switch import selected
ROOT=Path(__file__).resolve().parents[1]
class Filter2SwitchTests(TestCase):
    def test_documented_fixed_states_require_intended_bridge(self):
        self.assertEqual([selected(p) for p in ("up","center","down")],[["HP"],["BP"],["LP"]])
        self.assertEqual([selected(p,None) for p in ("up","center","down")],[[],[],["LP"]])
        self.assertNotEqual([selected(p,(2,5)) for p in ("up","center","down")],[["HP"],["BP"],["LP"]])
        with self.assertRaises(ValueError):selected("unknown")
    def test_actual_original_custom_pad_declarations_not_copper_certificate(self):
        r=json.loads((ROOT/"database/source-revision-audits/len-filter2-switch-356.json").read_text())
        self.assertEqual(len(r["original_footprints"]),2);self.assertEqual(r["external_bridge_required"],[3,5])
        for v in r["original_footprints"]:
            self.assertEqual(len(v["literal_pad_assignments"]),7)
            self.assertEqual(sum(p["literal_pad"]=="3" for p in v["literal_pad_assignments"]),3)
        self.assertFalse(r["actual_bridge_copper_continuity_qualified"]);self.assertFalse(r["dynamic_switch_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"]);self.assertEqual(r["physical_fidelity"],"not_run")
