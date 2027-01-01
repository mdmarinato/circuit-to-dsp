"""Actual native CSV runner and static JS CSV adapter, shared independent fixture."""
import argparse,csv,io,json,subprocess,sys,tempfile
from hashlib import sha256
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.run_ideal_loaded_blend import run,read_input
from scripts.check_bmc062_loaded_blend import reference
POSITIONS=((0.,1.),(1.,0.),(.5,.5),(.23,.77))
LIMIT=2e-6

def js_fixture():
    return subprocess.check_output(["node","-e",'''
require('./web/ideal-loaded-blend-kernel.js');require('./web/ideal-loaded-blend-runtime.js');
process.stdout.write(require('./web/ideal-loaded-blend-csv.js').fixture());
'''],cwd=ROOT,timeout=30)

def js_run(text,positions):
    return subprocess.check_output(["node","-e",'''
require('./web/ideal-loaded-blend-kernel.js');require('./web/ideal-loaded-blend-runtime.js');
const {text,positions}=JSON.parse(require('fs').readFileSync(0,'utf8'));
process.stdout.write(require('./web/ideal-loaded-blend-csv.js').run(text,positions,48000).csv);
'''],input=json.dumps({"text":text.decode("ascii"),"positions":positions}).encode(),cwd=ROOT,timeout=30)

def parse(data):
    rows=list(csv.reader(io.StringIO(data.decode("ascii"))))
    if rows.pop(0)!=["out1","out2"] or any(len(row)!=2 for row in rows):raise ValueError("Invalid output columns")
    out=np.asarray([[float(v)for v in r]for r in rows])
    if not np.isfinite(out).all():raise ValueError("Nonfinite output")
    return out

def measure():
    fixture=js_fixture();rows=[]
    with tempfile.TemporaryDirectory()as tmp:
        p=Path(tmp);source=p/"fixture.csv";source.write_bytes(fixture)
        for i,positions in enumerate(POSITIONS):
            target=p/f"native-{i}.csv";receipt=run(source,target,48000,positions)
            native=target.read_bytes();js=js_run(fixture,positions)
            x=read_input(source,48000,positions)
            want=np.asarray([[reference(f1,0.,100000.,(l1,r1))[4],reference(f2,0.,100000.,(l2,r2))[4]]
                             for l1,r1,l2,r2,f1,f2 in x])
            a,b=parse(native),parse(js)
            if a.shape!=want.shape or b.shape!=want.shape or receipt["frames"]!=len(x):raise ValueError("Incomplete host output")
            n=float(np.max(abs(a-want)));j=float(np.max(abs(b-want)));d=float(np.max(abs(a-b)))
            rows.append({"electrical_positions":positions,"frames":len(x),"native_sha256":sha256(native).hexdigest(),
                         "JS_sha256":sha256(js).hexdigest(),"native_max_error":n,"JS_max_error":j,
                         "native_JS_max_delta":d,"pass":max(n,j,d)<=LIMIT})
    return {"scope":"actual_static_JS_CSV_and_compiled_native_local_runner_ideal_signal_parity",
            "fixture_sha256":sha256(fixture).hexdigest(),"sample_rate_Hz":48000,"profiles":len(rows),
            "scalars_per_host":sum(r["frames"]*2 for r in rows),"limit_V":LIMIT,"rows":rows,
            "passes":sum(r["pass"]for r in rows),"actual_browser_interaction_qualified":False,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

if __name__=="__main__":
    print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
