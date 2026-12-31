"""Bound primary SSI2140 pin and nominal limits without chip claims."""
from hashlib import sha256
import json
from unittest import TestCase
from scripts.check_len_vcf4p_parts import ROOT,DOC_SHA,SSI,ROLES


class LenVCF4PPartsTests(TestCase):
    def test_documentary_boundaries(self):
        raw=(ROOT/"database/source-revision-audits/len-vcf4p-parts-522.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"b9f6b888dbfe3f5bd9322941901353a70876e0000646d9517254292e79b077d6")
        r=json.loads(raw)
        self.assertEqual(r["datasheet_sha256"],DOC_SHA)
        self.assertEqual(r["pin_roles"],[{"pin":k,"role":v,"source_net":SSI[k]} for k,v in ROLES.items()])
        self.assertTrue(r["source_pins_7_and_8_same_net"])
        self.assertTrue(r["source_pins_9_and_19_same_net"])
        self.assertEqual(r["source_nominal_series_range_ohm"],[33000,43000])
        self.assertEqual(r["manufacturer_expo_input_range_V"],[-.1,.3])
        self.assertAlmostEqual(r["conditional_ideal_q_driver_V_at_typ_oscillation"],4.44)
        self.assertTrue(r["author_R31_scaling_variation_unresolved"])
        for k in ("actual_cutoff_tracking_measured","actual_SSI2140_model_obtained","actual_resonance_qualified","whole_circuit_DSP_qualified"):
            self.assertFalse(r[k])
        self.assertEqual(r["physical_fidelity"],"not_run")
