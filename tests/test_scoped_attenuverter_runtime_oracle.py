"""Actual static JS causal implementation versus independent earlier causal oracle."""
import json
from pathlib import Path
import subprocess
from unittest import TestCase
import numpy as np
from scripts.check_scoped_attenuverter_portability import source_bank,profile_key
from scripts.export_scoped_attenuverter_source import profile_id
from scripts.check_len_attenuverter_host import js_render
from scripts.check_len_adder_host import js_compile
ROOT=Path(__file__).resolve().parents[1]

class ScopedAttenuverterRuntimeOracleTests(TestCase):
    def test_all_48_exact_static_js_profiles_against_independent_causal_oracle(self):
        n=np.arange(512,dtype=np.int64)
        x=np.column_stack([((n*3)%127-63)/2048,((n*5+17)%127-63)/2048])
        for p in source_bank()["profiles"]:
            oracle=js_render(js_compile(p["source"]),x)
            raw=subprocess.check_output(["node","-e",'''
const fs=require('fs');require('./web/scoped-attenuverter-kernels.js');
const h=require('./web/scoped-attenuverter-runtime.js');
const p=JSON.parse(fs.readFileSync(0,'utf8'));
console.log(JSON.stringify(h.render(p.id,p.x)));
'''],input=json.dumps({"id":profile_id(profile_key(p)),"x":x.tolist()}).encode(),cwd=ROOT,timeout=30)
            actual=np.asarray(json.loads(raw))
            self.assertEqual(actual.shape,(512,2))
            self.assertLess(float(np.max(abs(actual-oracle))),1e-12)
