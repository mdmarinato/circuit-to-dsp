"""Generic compiled fixed ideal profile evidence does not promote hardware."""
import json
from hashlib import sha256
from unittest import TestCase

import numpy as np

from scripts.check_ideal_hp_loop_runtime import ROOT,PRIOR,RATE,FRAMES,source,render,coefficients


class IdealHPLoopRuntimeTests(TestCase):
    def test_exact_receipt(self):
        raw=(ROOT/"database/source-revision-audits/ideal-hp-loop-runtime-782.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"efe3c5fe25f25c76de801adf95dd375b929c982b93bf082d2d312f5bae39ceac")
        r=json.loads(raw)
        self.assertEqual(r["prior_transient_sha256"],PRIOR)
        self.assertEqual((r["rate_hz"],r["frames_per_case"],r["passes"]),(RATE,FRAMES,9))
        self.assertEqual(r["scalar_comparisons_per_host"],9*FRAMES*4)
        for row in r["rows"]:
            self.assertEqual(sha256(source(row["imposed_incremental_resistance_ohm"],row["resonance_fraction"]).encode()).hexdigest(),row["source_sha256"])
            self.assertTrue(row["pass"])
            self.assertLessEqual(row["native_max_error_v"],r["limit_v"])
        self.assertTrue(r["JS_partition_and_repeat_exact"])
        self.assertTrue(r["native_repeat_exact"])
        self.assertFalse(r["real_time_device_and_plugin_ABI_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])

    def test_input_scope_and_shapes(self):
        m,p,c,o=coefficients(1000.,.5)
        self.assertEqual((m.shape,p.shape,c.shape,o.shape),((6,6),(6,),(6,),(4,6)))
        for x in (np.zeros(30),np.full(8192,.5),np.full(8192,np.nan)):
            with self.assertRaises(ValueError):render(1000.,.5,x)
