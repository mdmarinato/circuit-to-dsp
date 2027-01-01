"""Combined exact visible route preserves both independent guard dimensions."""
from hashlib import sha256
import json
from unittest import TestCase
from scripts.check_super_svfs_panel_control_joint import ROOT,joint

class SuperSVFsJointPanelControlTest(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/super-svfs-panel-control-joint-625.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"2bfa47c83e88f8a63e5f98893851fa7d3355165a76c4346a8ef6fb420fdb0855")
        r=json.loads(raw);self.assertEqual((r["cases"],r["conditional_linear_passes"],r["passes"]),(63,51,38))
        self.assertEqual(sum(v["ideal_linear_interval_exceeded"]for v in r["rows"]),12)
        self.assertEqual(sum(v["nominal_gain_range_exceeded"]for v in r["rows"]),18)
        self.assertEqual(sum(v["ideal_linear_interval_exceeded"]and v["nominal_gain_range_exceeded"]for v in r["rows"]),5)
        self.assertFalse(r["actual_LM4040_D6_D8_V2164_gain_and_pot_angle_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
    def test_no_extra_virtual_ground_for_join(self):
        lines=joint("MODEL",5,-5,.5,1)
        self.assertIn("Rdirect2 directmid minusB 150k",lines)
        self.assertFalse(any(s.startswith(("Vplusport ","Vminusport ","Iplus ","Iminus "))for s in lines))
