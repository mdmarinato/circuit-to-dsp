"""Host operation fidelity is deliberately separate from mathematical-cyclic correctness."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_super_chorus_signal_host import ROOT,PROFILES,FRAMES,stimulus

class SuperChorusSignalHostTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/super-chorus-signal-host-805.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"908e24ea1a0fa4be339a440dd7e3ebc0f1a69c312fa05455809728c9b81e4eb0")
        r=json.loads(raw)
        self.assertEqual((r["matching_profiles"],r["scalar_comparisons"]),(4,518400))
        self.assertEqual([tuple(x["profile"])for x in r["rows"]],list(PROFILES))
        for row in r["rows"]:
            self.assertEqual(row["exact_matches_by_probe"],[FRAMES]*8)
            self.assertEqual(row["max_error_by_probe"],[0.]*8)
            self.assertEqual(row["host_index_wraps"],1)
        self.assertEqual([x["host_phase_changed"]for x in r["rows"]],[True,True,True,False])
        self.assertEqual(r["prior_cyclic_interpolation_refusals_retained"],10)
        self.assertFalse(r["actual_MCU_irq_and_pin_mapping_qualified"])
    def test_stimulus_boundary(self):
        a=stimulus()
        self.assertEqual(len(a),FRAMES)
        self.assertEqual(a[0][1],1)
        self.assertTrue(all(-500<=v<=500 and tick in (0,1)for v,tick in a))
        self.assertTrue(all(v==0 for v,tick in a[12000:]))
