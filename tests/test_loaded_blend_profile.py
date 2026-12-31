"""Bounded ideal four-input/two-output profile, not physical hardware equivalence."""
import json
from hashlib import sha256
from unittest import TestCase
from circuit2dsp.loaded_blend_profile import VULT_SOURCE,validate_frame
from scripts.check_loaded_blend_profile_runtime import ROOT

class LoadedBlendProfileTest(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/ideal-loaded-blend-profile-659.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"46da86248690457a744a8ae16414dbb4b4ee7305073d4340e655f9cbc57b5117")
        r=json.loads(raw)
        self.assertEqual(r["source_sha256"],sha256(VULT_SOURCE.encode()).hexdigest())
        self.assertEqual((r["frames"],r["scalar_comparisons"]),(1125,2250))
        self.assertTrue(r["pass"])
        self.assertTrue(r["basis_isolation_exact"])
        self.assertTrue(r["JS_repeat_and_partition_exact"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])

    def test_scope(self):
        self.assertEqual(validate_frame([0,1,-1,0,.5,1]),(0.,1.,-1.,0.,.5,1.))
        for bad in ([0]*5,[0,0,0,0,float("nan"),1],[float("inf"),0,0,0,0,1],
                    [10**400,0,0,0,0,1],[True,0,0,0,0,1],[0,0,0,0,-1,1]):
            with self.subTest(bad=bad),self.assertRaises(ValueError):
                validate_frame(bad)
