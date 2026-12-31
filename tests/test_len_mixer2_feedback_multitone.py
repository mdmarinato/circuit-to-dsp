import json
from pathlib import Path
from unittest import TestCase
import numpy as np
from scripts.check_len_mixer2_feedback_multitone import stimulus, TONES, RATE, SETTLE, WINDOW, TAIL, FIT, FREQS
ROOT=Path(__file__).resolve().parents[1]
RECEIPTS=ROOT/"database/source-revision-audits"


class Mixer2FeedbackMultitoneTests(TestCase):
    def test_disjoint_coherent_six_channel_synthetic_tones(self):
        x=stimulus()
        self.assertEqual(x.shape,(SETTLE+WINDOW+TAIL,6))
        self.assertTrue(np.all(x[-TAIL:]==0))
        f=[hz for fs in TONES for hz in fs]
        prior=json.loads(FIT.read_text())
        self.assertEqual(len(set(f)),12)
        self.assertFalse(set(f)&(set(FREQS)|set(prior["training_hz"])|set(prior["holdout_hz"])|set(prior["independent_hz"])))
        t=np.arange(SETTLE,SETTLE+WINDOW)
        w=np.exp(-2j*np.pi*np.outer(np.asarray(f)/RATE,t))/WINDOW
        spectrum=w@x[SETTLE:SETTLE+WINDOW]
        for i in range(6):
            self.assertTrue(np.all(abs(spectrum[2*i:2*i+2,i])>.02))
            self.assertTrue(np.all(abs(np.delete(spectrum[:,i],[2*i,2*i+1]))<1e-12))

    def test_actual_widened_joint_and_independent_scalar_verdicts(self):
        r=json.loads((RECEIPTS/"len-mixer2-feedback-multitone-277.json").read_text())
        self.assertEqual(len(r["hosts"]),8)
        self.assertEqual(len(r["observations"]),192)
        self.assertEqual(sum(v["active"] for v in r["observations"]),144)
        for v in r["observations"]:
            for name in ("wide_float_literals","wide_decimal_literals"):
                for precision in ("wide","scalar"):
                    for mode in ("joint","solo"):
                        self.assertTrue(v[f"{name}_{precision}_{mode}"]["pass"])
        for h in r["hosts"]:
            for v in h["statistics"].values():
                self.assertTrue(v["reset_exact"])
                self.assertLess(v["wide_superposition_peak_v"],1e-15)
                self.assertLess(v["scalar_superposition_peak_v"],5e-8)
        self.assertFalse(r["oversampled_host_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
