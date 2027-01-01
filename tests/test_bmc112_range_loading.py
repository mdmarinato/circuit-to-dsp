"""Fine range source load and shared wiper selection remain explicit."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc112_range_loading import ROOT,reference
class BMC112RangeLoadingTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc112-range-loading-1036.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"67b75fe33c52f186b6e038cd6bd6cd859bffb1c8e37e0d596d654afc2ac73233")
        r=json.loads(raw)
        self.assertEqual((len(r["rows"]),r["passes"]),(72,72))
        self.assertAlmostEqual(r["unloaded_fine_range_v"],25/9)
        self.assertEqual((r["author_fine_range_p2_v"],r["author_fine_range_p3_v"]),(2.6,2.7))
        for q in r["rows"]:
            w=reference(q["range_mode"],q["electrical_positions"],q["settled_addresses"],q["imposed_wiper_load_ohm_each"])
            self.assertLessEqual(max(abs(a-b)for a,b in zip(q["actual_v"],w)),r["limit_v"])
        self.assertFalse(r["actual_regulator_mux_and_buffer_input_impedance_qualified"])
