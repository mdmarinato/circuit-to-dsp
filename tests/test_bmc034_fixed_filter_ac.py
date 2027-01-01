"""Single visible filter: both source capacitance alternatives and imposed switch states."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc034_fixed_filter_ac import ROOT,CAPS,STATES,FRACTIONS,LOADS,FREQS
class BMC034FixedACTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc034-fixed-filter-ac-964.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"bc7e02482fe3856f16ab7b86e4594c74e12951e5b4b363642a7fefa68cda20d2")
        r=json.loads(raw)
        self.assertEqual((r["passes"],len(r["rows"])),(432,432))
        self.assertEqual(len({(q["integrator_cap_f"],q["imposed_joint_switch_state_ohm"],q["resonance_fraction_from_grounded_end"],tuple(q["output_loads_ohm"]),q["frequency_hz"])for q in r["rows"]}),len(CAPS)*len(STATES)*len(FRACTIONS)*len(LOADS)*len(FREQS))
        self.assertFalse(r["actual_switch_resistance_and_timing_qualified"])
        self.assertFalse(r["actual_second_channel_connectivity_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
