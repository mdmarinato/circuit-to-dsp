"""Generic fixed BMC066 ideal six-output Vult JS/native routing host."""
import argparse
import json
import subprocess
import sys
import tempfile
from hashlib import sha256
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_bmc066_intake import pinned
from scripts.check_bmc066_six_outputs import MASKS,SOURCE,LOADS,reference
from scripts.check_ideal_spreader_runtime import JS as BASE_JS,CPP as BASE_CPP,stimulus,RATE,FRAMES
JS=BASE_JS.replace("length:4","length:6")
CPP=BASE_CPP.replace('<<Circuit_route_ret_3(c)<<"\\n"','<<Circuit_route_ret_3(c)<<" "<<Circuit_route_ret_4(c)<<" "<<Circuit_route_ret_5(c)<<"\\n"')
JS_LIMIT=1e-7
NATIVE_LIMIT=2e-6
def profiles():
    return [(mask,rs,load)for mask in MASKS for rs,load in zip(SOURCE,LOADS)]
def source(profile):
    mask,rs,loads=profile
    x=reference(mask,(1.,0.),rs,loads)[-6:];y=reference(mask,(0.,1.),rs,loads)[-6:]
    lines=["// Generic conditional ideal six-output route.","fun route(a:real,b:real) {"]
    lines += [f"  val o{i}=({v:.17e})*a+({w:.17e})*b;"for i,(v,w)in enumerate(zip(x,y))]
    lines += ["  return (o0,o1,o2,o3,o4,o5);","}","fun process(x:real):real { val (a,b,c,d,e,f)=route(x,0.0); return a; }",
              "fun noteOn(note:int,velocity:int,channel:int) {}","fun noteOff(note:int,channel:int) {}","fun controlChange(control:int,value:int,channel:int) {}"]
    return "\n".join(lines)+"\n"
def render(profile,x):
    if x.ndim!=2 or x.shape[1]!=2 or not np.isfinite(x).all()or np.max(abs(x))>1:raise ValueError("Invalid bounded frames")
    compiler=ROOT/"node_modules/.bin/vultc";s=source(profile)
    with tempfile.TemporaryDirectory()as td:
        p=Path(td);(p/"Circuit.vult").write_text(s)
        js=subprocess.check_output([compiler,"-jscode",p/"Circuit.vult"],text=True,timeout=30)
        j=np.asarray(json.loads(subprocess.check_output(["node","-e",JS],input=json.dumps({"js":js,"x":x.tolist()}).encode(),timeout=30)))
        subprocess.run([compiler,"-ccode","-o","circuit","Circuit.vult"],cwd=p,check=True,capture_output=True,timeout=30)
        (p/"host.cpp").write_text(CPP);subprocess.run(["c++","-O2","-std=c++17","-ffp-contract=off","-I",str(ROOT/"plugins"),"circuit.cpp","host.cpp","-o","host"],cwd=p,check=True,capture_output=True,timeout=30)
        payload="".join(" ".join(f"{v:.17g}"for v in row)+"\n"for row in x).encode()
        raw=subprocess.check_output([p/"host"],input=payload,timeout=30)
        if raw!=subprocess.check_output([p/"host"],input=payload,timeout=30):raise ValueError("Native replay differs")
        bad=subprocess.run([p/"host"],input=b"0 1.5\n",capture_output=True,timeout=30)
        if bad.returncode!=2 or bad.stdout:raise ValueError("Out-of-range native accepted")
        c=np.asarray([[float(v)for v in line.split()]for line in raw.decode().splitlines()])
    if j.shape!=(len(x),6)or c.shape!=j.shape or not np.isfinite(j).all()or not np.isfinite(c).all():raise ValueError("Incomplete output")
    return s,j,c
def measure(directory):
    d=pinned(directory);x=stimulus();rows=[]
    for p in profiles():
        mask,rs,loads=p;s,j,c=render(p,x);want=np.asarray([reference(mask,v,rs,loads)[-6:]for v in x])
        ej=float(np.max(abs(j-want)));ec=float(np.max(abs(c-want)))
        rows.append({"patched_inputs":mask,"source_resistance_ohm":rs,"load_ohm":loads,"source_sha256":sha256(s.encode()).hexdigest(),
                     "js_trace_sha256":sha256(j.astype("<f8").tobytes()).hexdigest(),"native_trace_sha256":sha256(c.astype("<f8").tobytes()).hexdigest(),
                     "js_error_v":ej,"native_error_v":ec,"js_pass":ej<=JS_LIMIT,"native_pass":ec<=NATIVE_LIMIT})
    return {"scope":"BMC066_generic_fixed_ideal_six_output_route_Vult_JS_and_native",
            "original_source_sha256":sha256(d["documentation.pdf"]).hexdigest(),"rows":rows,"rate_hz":RATE,"frames_per_profile":FRAMES,
            "scalar_comparisons_per_host":len(rows)*FRAMES*6,"js_passes":sum(q["js_pass"]for q in rows),
            "native_passes":sum(q["native_pass"]for q in rows),"js_limit_v":JS_LIMIT,"native_limit_v":NATIVE_LIMIT,
            "actual_TL072_jacks_or_plugin_ABI_qualified":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),sort_keys=True,separators=(",",":"),allow_nan=False))
