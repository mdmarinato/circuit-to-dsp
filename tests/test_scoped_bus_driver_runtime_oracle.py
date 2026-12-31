"""Actual static six-observation runtime against independent prior causal oracle."""
import json
from pathlib import Path
import subprocess
from unittest import TestCase
import numpy as np
from scripts.check_scoped_bus_driver_portability import source_bank,key
from scripts.export_scoped_bus_driver_source import profile_id
from scripts.check_len_bus_driver_host import js_render
from scripts.check_len_adder_host import js_compile
ROOT=Path(__file__).resolve().parents[1]
class ScopedBusDriverOracleTests(TestCase):
    def test_all_exact_32_against_independent_causal_oracle(self):
        n=np.arange(512,dtype=np.int64)
        x=np.column_stack([((n*3)%127-63)/2048,((n*5+17)%127-63)/2048])
        for p in source_bank()["profiles"]:
            oracle=js_render(js_compile(p["source"]),x)
            raw=subprocess.check_output(["node","-e",'''
const fs=require('fs');require('./web/scoped-bus-driver-kernels.js');
const h=require('./web/scoped-bus-driver-runtime.js');
const p=JSON.parse(fs.readFileSync(0,'utf8'));console.log(JSON.stringify(h.render(p.id,p.x)));
'''],input=json.dumps({"id":profile_id(key(p)),"x":x.tolist()}).encode(),cwd=ROOT,timeout=30)
            actual=np.asarray(json.loads(raw));self.assertEqual(actual.shape,(512,6))
            self.assertLess(float(np.max(abs(actual-oracle))),1e-12)
