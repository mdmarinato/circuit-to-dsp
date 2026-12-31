"""Keep the conditional routing and explicit patch isolation guards."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_super_vcas_mixer_routing import ROOT, reference

class SuperVCAsMixerRoutingTest(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/super-vcas-mixer-routing-632.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"2c353cff10dd11e358219dd02d0f586d825ec9e7a4106bdcb2e8d7ab5f9c7607")
        r=json.loads(raw)
        self.assertEqual((r["conditioned_normal_states"],r["cases"],r["passes"],r["author_routing_passes"]),(8,64,64,4))
        self.assertTrue(all(c["OUT4_split_V"]==0 for c in r["author_routing_checks"]))
        self.assertGreater(abs(r["wrong_OUT2_carry_OUT4_V"]),r["limit_V"])
        self.assertGreater(r["wrong_middle_30k_error_V"],r["limit_V"])
        self.assertFalse(r["native_jack_contact_or_hierarchy_suffix_mapping_qualified"])
        self.assertFalse(r["actual_TL074_and_V2164_laws_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])

    def test_isolation(self):
        v=(50e-6,0.,0.,0.)
        self.assertLess(reference((True,True,True),v,10000.)[3],-1.)
        self.assertEqual(reference((True,False,True),v,10000.)[3],0.)
