"""Native macro gain/phase refusals remain distinct from ideal substage."""
from hashlib import sha256
import json
from collections import Counter
from unittest import TestCase
from scripts.check_len_noise_sh_tl072_signal import ROOT,TL072_SHA,deck

class LenNoiseSHTL072Test(TestCase):
    def test_exact_macro_receipt(self):
        raw=(ROOT/"database/source-revision-audits/len-noise-sh-tl072-signal-539.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"bb383b2938fbe01ea4d7ec10568504886a8fa155cada0a65befdc51157139853")
        r=json.loads(raw);self.assertEqual((r["observations"],r["passes"]),(540,378))
        self.assertEqual(r["model_sha256"],TL072_SHA)
        self.assertEqual(r["original_attempt"],"original_execution_refused")
        self.assertEqual(r["literal_U2_supply_names"],{"4":["-12VA"],"8":["+12VA"]})
        fails=Counter(x["frequency_hz"]for x in r["rows"]if not x["pass"])
        self.assertEqual(fails,{20000:54,40000:54,60000:54})
        self.assertLess(max(x["error_db"]for x in r["rows"]),.1)
        self.assertGreater(max(x["error_deg"]for x in r["rows"]),8)
        for flag in ("exact_packaged_TL072BCP_qualified","original_supply_network_qualified","noise_generator_and_spectrum_qualified","external_panel_routing_qualified","whole_circuit_DSP_qualified"):
            self.assertFalse(r[flag])
    def test_forced_boundary_changes_only_rail_or_load(self):
        a=deck("MODEL",10000,100000,11)
        self.assertEqual(a.replace("Vplus vp 0 11","Vplus vp 0 12").replace("Vminus vn 0 -11","Vminus vn 0 -12"),deck("MODEL",10000,100000,12))
        self.assertEqual(a.replace("Rwhite white 0 10000","Rwhite white 0 1000000"),deck("MODEL",1000000,100000,11))
