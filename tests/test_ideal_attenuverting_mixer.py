import json
from hashlib import sha256
from unittest import TestCase
from circuit2dsp.ideal_attenuverting_mixer import PROFILE_ID,VULT_SOURCE,validate_frame
from scripts.check_ideal_attenuverting_mixer import ROOT,PRIOR,measure


class IdealAttenuvertingMixerTest(TestCase):
    def test_scope_guards(self):
        valid=[0.]*5+[.5]*5
        self.assertEqual(validate_frame(valid),tuple(valid))
        for invalid in (valid[:-1],[.11]+valid[1:],[True]+valid[1:],[float("nan")]+valid[1:],valid[:-1]+[1.1]):
            with self.assertRaises(ValueError):validate_frame(invalid)

    def test_receipt_and_actual_compilers(self):
        raw=(ROOT/"database/source-revision-audits/ideal-attenuverting-mixer-695.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"39a1c622c3391875aee3c400f131d218f265050239ba7ce40782211b304d590e")
        r=json.loads(raw)
        self.assertEqual(r["source_sha256"],sha256(VULT_SOURCE.encode()).hexdigest())
        self.assertEqual(r["prior_receipt_sha256"],PRIOR)
        self.assertEqual(r["profile_id"],PROFILE_ID)
        self.assertEqual(r["scalar_comparisons_per_host"],6324)
        self.assertTrue(r["pass"]);self.assertFalse(r["whole_circuit_DSP_qualified"])
        current=measure()
        self.assertTrue(current["pass"])
        self.assertEqual(current["source_sha256"],r["source_sha256"])
        self.assertTrue(current["basis_isolation_exact"] and current["native_repeat_exact"] and current["JS_repeat_partition_exact"])
