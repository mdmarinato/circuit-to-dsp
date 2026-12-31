from hashlib import sha256
import itertools
import json
from pathlib import Path
from unittest import TestCase
import numpy as np
from scripts.check_len_attenuverter_discrete import coefficients,joint_source,MINIMAX_20K_SCALE
from scripts.check_len_attenuverter_mapping import minimax
from scripts.check_len_attenuverter_mask_holdout import qualified_fits,FRACTIONS
from scripts.check_len_attenuverter_signal_fit import evaluate
from scripts.check_len_attenuverter_host import FREQS,MINIMAX_HOLDOUT

ROOT=Path(__file__).resolve().parents[1]

class AttenuverterMinimaxHostTests(TestCase):
    def test_separate_domain_bound_mapping_and_stable_zeros(self):
        c,*_=minimax();self.assertEqual(c,MINIMAX_20K_SCALE)
        f=np.array([125,1000,10000,20000]);rate=384000
        z=np.exp(-2j*np.pi*f/rate);mapped=c*rate/np.pi*np.tan(np.pi*f/rate)
        fits=qualified_fits()
        for fit in fits.values():
            b,a=coefficients(fit,rate,mapping="minimax_20k_8x")
            np.testing.assert_allclose(np.polynomial.polynomial.polyval(z,b)/np.polynomial.polynomial.polyval(z,a),
                                       evaluate(fit,mapped),atol=1e-10,rtol=1e-10)
            self.assertTrue(np.all(abs(np.roots(a))<1))
            with self.assertRaises(ValueError):coefficients(fit,192000,mapping="minimax_20k_8x")
            with self.assertRaises(ValueError):coefficients(fit,rate,mapping="invented")
        b,_=coefficients(fits[(12,FRACTIONS[0],False,1,2)],rate,mapping="minimax_20k_8x")
        self.assertGreater(max(abs(np.roots(b))),1)

    def test_default_source_identity_and_candidate_results(self):
        old=json.loads((ROOT/"database/source-revision-audits/len-attenuverter-causal-host-240.json").read_text())
        r=json.loads((ROOT/"database/source-revision-audits/len-attenuverter-minimax-host-243.json").read_text())
        fits=qualified_fits()
        self.assertEqual(r["mapping"],"minimax_20k_8x")
        self.assertEqual(len(r["hosts"]),48)
        for host in old["hosts"]:
            q=tuple(host["gain_fraction"]);mask=tuple(host["mask"]);rail=host["rail_v"]
            source=joint_source(fits,rail,mask,q,384000)
            self.assertEqual(sha256(source.encode()).hexdigest(),host["identities"]["source_sha256"])
        expected=set(itertools.product((12,15),itertools.product((False,True),repeat=3),FRACTIONS,(1,2),(1,2),FREQS+MINIMAX_HOLDOUT))
        self.assertEqual({(v["rail_v"],tuple(v["mask"]),tuple(v["gain_fraction"]),v["driver"],v["output"],v["hz"]) for v in r["observations"]},expected)
        active=[v for v in r["observations"] if v["active"]];idle=[v for v in r["observations"] if not v["active"]]
        self.assertEqual((len(active),len(idle)),(924,1764))
        for name in ("JS_absolute","native_absolute","JS_wire_relative","native_wire_relative"):
            self.assertTrue(all(v[name]["pass"] for v in active))
            self.assertEqual(sum(not v[name]["pass"] for v in old["observations"] if v["active"]),2)
        self.assertTrue(all(v["JS_pass"] and v["native_pass"] for v in idle))
        for h in r["hosts"]:
            self.assertEqual(h["extra_latency_samples"],64)
            self.assertEqual(h["JS_partition_peak"],0)
            self.assertLess(h["JS_native_impulse_peak"],1e-7)
        self.assertFalse(r["whole_circuit_DSP_qualified"])
        self.assertFalse(r["actual_reference_qualified"])
        self.assertEqual(r["physical_fidelity"],"not_run")
