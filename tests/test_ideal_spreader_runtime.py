"""Keep exact source profiles and independent host precision guards."""
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_ideal_spreader_runtime import ROOT,profiles,source,render,oracle,stimulus,JS_LIMIT,FLOAT_LIMIT
import numpy as np

class IdealSpreaderRuntimeTests(TestCase):
    def test_receipt_and_scope(self):
        raw=(ROOT/"database/source-revision-audits/ideal-spreader-runtime-793.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"f3864b5f9ced6fd5a49da0aa2c2068a0163f6d61ff1cd8d5e4a7e16fab7b1b79")
        r=json.loads(raw);p=profiles()
        self.assertEqual((r["js_passes"],r["native_passes"],r["scalar_comparisons_per_host"]),(16,16,262144))
        self.assertEqual(r["refused_profile_indices"],[8,9,18,19])
        for i in r["refused_profile_indices"]:
            with self.assertRaises(ValueError):source(p[i])
        for row in r["rows"]:
            self.assertEqual(sha256(source(p[row["profile_index"]]).encode()).hexdigest(),row["source_sha256"])
            self.assertLessEqual(row["js_max_error_v"],JS_LIMIT)
            self.assertLessEqual(row["native_max_error_v"],FLOAT_LIMIT)
        self.assertFalse(r["whole_circuit_DSP_qualified"])
    def test_runtime_replay_and_guards(self):
        p=profiles()[6];x=stimulus()[:256];want=oracle(p,x);j,c=render(p,x)
        self.assertLessEqual(np.max(abs(j-want)),JS_LIMIT)
        self.assertLessEqual(np.max(abs(c-want)),FLOAT_LIMIT)
        x[0,1]=1.1
        with self.assertRaises(ValueError):render(p,x)
