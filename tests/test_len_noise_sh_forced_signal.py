"""Forced linear substage only, no white/pink noise process claim."""
from hashlib import sha256
import json,math
from unittest import TestCase
from scripts.check_len_noise_sh_forced_signal import ROOT,reference,deck

class LenNoiseSHForcedSignalTest(TestCase):
    def test_exact_receipt(self):
        raw=(ROOT/"database/source-revision-audits/len-noise-sh-forced-signal-538.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"8d8b3a144866a588690d3cc0c9aa1bf7d43719a42bc1fb2aef211c2a38f6b918")
        r=json.loads(raw);self.assertEqual((r["observations"],r["passes"]),(270,270))
        self.assertLess(max(x["absolute_error"]for x in r["rows"]),1e-7)
        self.assertGreater(r["wrong_C16_times_two_difference"],2)
        for flag in ("noise_source_dynamics_or_spectrum_qualified","external_panel_routing_qualified","actual_TL072_package_qualified","whole_circuit_DSP_qualified"):
            self.assertFalse(r[flag])
    def test_closed_form_and_load_boundary(self):
        a,w,p=reference(10000,100000,0)
        self.assertAlmostEqual(a.real,-100/15)
        self.assertAlmostEqual(w.real,a.real*10000/13900)
        self.assertAlmostEqual(p.real,-a.real)
        self.assertAlmostEqual(abs(reference(10000,10000,1/(2*math.pi*10000*10e-9))[2]),100/15/math.sqrt(2))
        self.assertNotEqual(reference(10000,10000,1000)[1],reference(100000,10000,1000)[1])
        self.assertEqual(reference(10000,10000,1000)[2],reference(10000,100000,1000)[2])
    def test_wrong_capacitor_mutates_only_target(self):
        self.assertEqual(deck(10000,100000).replace("C16 pink minustwo 10n","C16 pink minustwo 20n"),deck(10000,100000,True))
