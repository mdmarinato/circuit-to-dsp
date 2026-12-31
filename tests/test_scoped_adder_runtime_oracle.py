"""Actual browser-compatible generated JS against earlier causal JS oracle."""
import json
from pathlib import Path
import subprocess
from unittest import TestCase
import numpy as np
from scripts.export_scoped_adder import select,BOUNDARIES
from scripts.export_scoped_adder_source import profile_id
from scripts.check_len_adder_host import js_compile,js_render
ROOT=Path(__file__).resolve().parents[1]


class ScopedRuntimeOracleTests(TestCase):
    def test_actual_runtime_against_pinned_signal_host_for_all_six_profiles(self):
        rng=np.random.default_rng(42)
        x=rng.uniform(-.05,.05,(512,6))
        for rail in (12,15):
            for b in BOUNDARIES:
                source,_,_,_=select(rail,b)
                oracle=js_render(js_compile(source),x,8)
                raw=subprocess.check_output(["node","-e",'''
const fs=require('fs');require('./web/scoped-adder-kernels.js');
const h=require('./web/scoped-adder-runtime.js');
const p=JSON.parse(fs.readFileSync(0,'utf8'));
console.log(JSON.stringify(h.render(p.id,p.x)));
'''],input=json.dumps({"id":profile_id(rail,b),"x":x.tolist()}).encode(),cwd=ROOT,timeout=30)
                actual=np.asarray(json.loads(raw))
                self.assertEqual(actual.shape,(512,2))
                self.assertLess(float(np.max(abs(actual-oracle))),1e-12)
