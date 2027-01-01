import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_ideal_attenuverting_mixer_holdout import ROOT,PRIOR,frames,LIMIT
from circuit2dsp.ideal_attenuverting_mixer import VULT_SOURCE


class IdealAttenuvertingMixerHoldoutTest(TestCase):
    def test_independent_holdout_receipt(self):
        raw=(ROOT/"database/source-revision-audits/ideal-attenuverting-mixer-holdout-696.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"fc4455f19670b0de1fa6385f261f313302a9f6c8bcd960bcc514f8263a5eb445")
        r=json.loads(raw)
        self.assertEqual(r["prior_host_receipt_sha256"],PRIOR)
        self.assertEqual(r["source_sha256"],sha256(VULT_SOURCE.encode()).hexdigest())
        self.assertEqual(r["fixture_sha256"],sha256(json.dumps(frames(),separators=(",",":"),allow_nan=False).encode()).hexdigest())
        self.assertEqual(r["scalar_comparisons_per_host"],960)
        self.assertTrue(r["pass"])
        for key in ("JS_max_error_per_observation_V","native_max_error_per_observation_V"):
            self.assertEqual(len(r[key]),6)
            self.assertLessEqual(max(r[key]),LIMIT)
        self.assertFalse(r["whole_circuit_DSP_qualified"])
