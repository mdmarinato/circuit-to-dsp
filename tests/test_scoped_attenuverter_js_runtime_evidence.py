import json
from itertools import product
from unittest import TestCase
from scripts.check_scoped_attenuverter_js_runtime import ROOT,TONES,LIMITS,IDLE_LIMIT
from scripts.check_scoped_attenuverter_portability import source_bank,profile_key
from scripts.check_scoped_attenuverter_simultaneous import TONES as DIRECT_TONES
from scripts.check_scoped_attenuverter_runner import TONES as RUNNER_TONES

class ScopedAttenuverterJsEvidenceTests(TestCase):
    def test_new_actual_all_profile_receipt(self):
        r=json.loads((ROOT/"database/source-revision-audits/len-attenuverter-scoped-js-runtime-325.json").read_text())
        self.assertEqual(r["latency_samples"],64);self.assertFalse(r["whole_circuit_DSP_qualified"])
        self.assertEqual(r["physical_fidelity"],"not_run")
        self.assertFalse({f for fs in TONES for f in fs}&{f for sets in (DIRECT_TONES,RUNNER_TONES) for fs in sets for f in fs})
        original={profile_key(v):v["original_identity"]["source_sha256"] for v in source_bank()["profiles"]}
        self.assertEqual(len(r["hosts"]),48);self.assertEqual({profile_key(v) for v in r["hosts"]},set(original))
        for h in r["hosts"]:
            self.assertEqual(h["source_sha256"],original[profile_key(h)])
            self.assertRegex(h["js_sha256"],r"^[a-f0-9]{64}$")
            self.assertTrue(h["repeat_exact"] and h["block_exact"])
        for key in original:
            rows=[v for v in r["observations"] if profile_key(v)==key]
            self.assertEqual(len(rows),8)
            self.assertEqual({(v["driver"],v["output"],v["hz"]) for v in rows},
                             {(d,j,f) for d,j in product((1,2),repeat=2) for f in TONES[d-1]})
        a=[v for v in r["observations"] if v["active"]];i=[v for v in r["observations"] if not v["active"]]
        self.assertEqual((len(a),len(i)),(132,252))
        self.assertTrue(all(v["pass"] and v["db"]<=LIMITS[0] and v["deg"]<=LIMITS[1] for v in a))
        self.assertTrue(all(v["pass"] and v["idle_v_per_unit"]<=IDLE_LIMIT for v in i))
