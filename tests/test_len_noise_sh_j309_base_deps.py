"""Base install can import both studies and independent replay stays exact."""
from hashlib import sha256
import json,subprocess,sys
from unittest import TestCase
from scripts.check_len_noise_sh_j309_acquire import ROOT,independent

class LenNoiseSHBaseDependenciesTest(TestCase):
    def test_exact_replay_receipt(self):
        raw=(ROOT/"database/source-revision-audits/len-noise-sh-j309-base-deps-546.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"6dd0acf29fc9a9ae4f32c806b0f1586600d7098120855e09be73d14a211d0179")
        r=json.loads(raw)
        for key,n in (("acquire",72),("hold",36)):
            d=r["replay"][key];self.assertEqual((d["observations"],d["native_trace_and_observation_exact"],d["passes"]),(n,n,n))
            self.assertLess(d["max_independent_reference_difference_V"],1e-8)
    def test_import_without_optional_scipy(self):
        code="""import importlib.abc,sys
class Block(importlib.abc.MetaPathFinder):
    def find_spec(self,fullname,path=None,target=None):
        if fullname=="scipy" or fullname.startswith("scipy."):raise ModuleNotFoundError("SciPy disabled")
sys.meta_path.insert(0,Block())
import scripts.check_len_noise_sh_j309_acquire,scripts.check_len_noise_sh_j309_hold
"""
        subprocess.run([sys.executable,"-c",code],cwd=ROOT,check=True,timeout=15)
    def test_fixed_step_integrator_does_not_stall(self):
        p={"VTO":"-2","BETA":"3m","LAMBDA":"5m"}
        positive=independent(p,.1);negative=independent(p,-.1)
        self.assertGreater(positive[4],.02);self.assertLess(negative[4],-.02)
        self.assertAlmostEqual(positive[-1],.1,places=7);self.assertAlmostEqual(negative[-1],-.1,places=7)
