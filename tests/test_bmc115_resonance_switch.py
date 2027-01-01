"""Internal route is invariant; external route toggles polarity."""
import json
from unittest import TestCase
import numpy as np
from scripts.check_bmc115_resonance_switch import ROOT,reference
class BMC115ResonanceSwitchTests(TestCase):
    def test_receipt(self):
        r=json.loads((ROOT/"database/source-revision-audits/bmc115-resonance-switch-1068.json").read_text())
        self.assertEqual((len(r["rows"]),r["passes"]),(768,768))
        self.assertGreater(r["omitted_100pF_mutant_error"],2.)
        for q in r["rows"]:
            w=reference(q["switch_route"],q["imposed_drives"],q["electrical_fractions"],q["forced_base_load_ohm"],q["hz"])
            self.assertLessEqual(max(abs(np.array([complex(*z)for z in q["actual"]])-w)),r["limit_v_per_v"])
        self.assertTrue(r["open_route_is_disconnected_test_not_claimed_toggle_detent"])
        self.assertFalse(r["actual_leds_opamp_bandwidth_and_closed_loop_stability_qualified"])
    def test_routing(self):
        a=reference("SA",(0.,1.),(1.,1.),10000.,1000.)[3]
        b=reference("SC",(0.,1.),(1.,1.),10000.,1000.)[3]
        self.assertAlmostEqual(abs(a+b),0.)
        self.assertEqual(reference("open",(0.,1.),(1.,1.),10000.,1000.)[3],0.)
        self.assertEqual(reference("SA",(1.,0.),(1.,1.),10000.,1000.)[3],reference("SC",(1.,0.),(1.,1.),10000.,1000.)[3])
