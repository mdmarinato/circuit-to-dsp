"""Manufacturer pin table and application boundaries, not a chip model."""
from hashlib import sha256
import json
from unittest import TestCase
from scripts.check_len_vco2131_parts import ROOT,DOC_SHA,ROLES,SSI


class LenVCO2131PartsTests(TestCase):
    def test_primary_pin_and_nominal_limits(self):
        raw=(ROOT/"database/source-revision-audits/len-vco2131-parts-511.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"c4ade65c83301fff4baa1f63f1913933dfe8826108bf481c765c7747f17ba727")
        r=json.loads(raw)
        self.assertEqual(r["manufacturer_datasheet_sha256"],DOC_SHA)
        self.assertEqual(r["pin_roles"],[{"pin":k,"role":v,"source_net":SSI[k]} for k,v in ROLES.items()])
        self.assertEqual(r["manufacturer_bandwidth_compensation"],{"resistance_ohm":270,"capacitance_F":10e-9})
        self.assertEqual(r["source_bandwidth_part_code_ohm"],470)
        self.assertAlmostEqual(r["conditional_ideal_pitch_current_A_per_V"],10e-6)
        self.assertGreater(min(r["conditional_ideal_source_scale_current_A_range"]),r["manufacturer_approximate_scale_target_A_for_10uA_oct"])
        self.assertTrue(r["pin_table_has_no_sine_or_time_reverse_pin"])
        for k in ("source_bandwidth_installed_value_verified","scale_range_approximation_is_measured_tracking",
                    "actual_internal_exponential_current_known","actual_SSI2131_model_obtained","installed_parts_verified","whole_circuit_DSP_qualified"):
            self.assertFalse(r[k])
        self.assertEqual(r["physical_fidelity"],"not_run")
