import json
from unittest import TestCase
from scripts.check_scoped_bus_driver_js_runtime import ROOT,TONES,LIMITS,IDLE_LIMIT,OUT_PROBES
from scripts.check_scoped_bus_driver_portability import source_bank,key
from scripts.check_scoped_bus_driver_simultaneous import TONES as DIRECT
from scripts.check_scoped_bus_driver_runner import TONES as RUNNER
class BusDriverJsRuntimeEvidenceTests(TestCase):
    def test_disjoint_actual_complete_32_profile_receipt(self):
        r=json.loads((ROOT/"database/source-revision-audits/len-bus-driver-scoped-js-runtime-341.json").read_text())
        self.assertFalse({f for fs in TONES for f in fs}&{f for sets in (DIRECT,RUNNER) for fs in sets for f in fs})
        original={key(v):v["original_identity"]["source_sha256"] for v in source_bank()["profiles"]}
        self.assertEqual(len(r["hosts"]),32);self.assertEqual({key(v) for v in r["hosts"]},set(original))
        for h in r["hosts"]:
            self.assertEqual(h["source_sha256"],original[key(h)]);self.assertRegex(h["js_sha256"],r"^[a-f0-9]{64}$")
            self.assertTrue(h["repeat_exact"] and h["block_exact"] and h["terminal_relation_exact"])
        for k in original:
            rows=[v for v in r["observations"] if key(v)==k];self.assertEqual(len(rows),24)
            self.assertEqual({(v["driver"],v["port"],v["hz"]) for v in rows},{(d,p,f) for d in (0,1) for p in OUT_PROBES for f in TONES[d]})
        a=[v for v in r["observations"] if v["active"]];i=[v for v in r["observations"] if not v["active"]]
        self.assertEqual((len(a),len(i)),(160,608))
        self.assertTrue(all(v["pass"] and v["db"]<=LIMITS[0] and v["deg"]<=LIMITS[1] for v in a))
        self.assertTrue(all(v["pass"] and v["idle_v"]<=IDLE_LIMIT for v in i))
        for k in ("whole_circuit_DSP_qualified","actual_power_qualified","actual_vendor_model_qualified","bus_interaction_qualified"):self.assertFalse(r[k])
        self.assertEqual(r["physical_fidelity"],"not_run")
