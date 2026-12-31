"""Bound actual forced control stages and explicit source-range refusals."""
from hashlib import sha256
import json
from unittest import TestCase
from scripts.check_len_vcf4p_control import ROOT,TL074_SHA,TL072_SHA,EXPO_RANGE,Q_RANGE


class LenVCF4PControlTests(TestCase):
    def test_forced_control_and_nominal_range_refusals(self):
        raw=(ROOT/"database/source-revision-audits/len-vcf4p-control-528.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"8337f90d60321732cb445b3f2f7f55c17ac89af7b2605d77dfddec02c607d618")
        r=json.loads(raw)
        self.assertEqual((r["TL074_model_sha256"],r["TL072_model_sha256"]),(TL074_SHA,TL072_SHA))
        self.assertEqual((r["observations"],r["linear_cases_passed"],r["nominal_port_cases_eligible"],r["combined_boundary_cases_passed"]),(120,24,12,12))
        self.assertEqual(sum(not EXPO_RANGE[0]<=x["actual"][2]<=EXPO_RANGE[1] for x in r["rows"]),6)
        self.assertEqual(sum(not Q_RANGE[0]<=x["actual"][4]<=Q_RANGE[1] for x in r["rows"]),6)
        self.assertGreater(r["wrong_scale_resistor_expo_voltage_difference_V"],.02)
        self.assertFalse(r["actual_TEMPCO_thermal_behavior_included"])
        self.assertFalse(r["actual_Q_port_behavior_included"])
        self.assertFalse(r["actual_cutoff_or_resonance_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
