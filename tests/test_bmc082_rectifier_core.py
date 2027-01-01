"""Keep finite/infinite gain deviation and rail refusals independent."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc082_rectifier_core import ROOT
class BMC082CoreStateTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc082-rectifier-core-972.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"11513fa4bf84afe5ad80f2770dc18417a2e3e42410ff6d72e6e1fa75435af805")
        r=json.loads(raw)
        self.assertEqual((r["numeric_passes"],len(r["rows"]),r["rail_refusals"]),(54,60,6))
        self.assertTrue(all(q["forced_coupled_node_v"]==-8 for q in r["rows"]if not q["numeric_pass"]))
        self.assertTrue(all(q["actual_v_and_a"][4]<0 for q in r["rows"]))
        self.assertFalse(r["actual_diode_conduction_and_TL074_headroom_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
