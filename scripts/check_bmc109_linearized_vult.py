"""Actual compiled Vult conditional perturbation state, no nonlinear promotion."""
import json
import subprocess
import sys
import tempfile
from hashlib import sha256
from pathlib import Path
import numpy as np
from scipy.linalg import expm
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_bmc109_generic_pair_pulse import coefficients,reference,stimulus,PROFILES,RATE,FRAMES,LIMIT
from scripts.check_ideal_hp_loop_runtime import expression,JS,CPP
JS=JS.replace("x.length-4224","x.length-1152").replace("1,127,4096","1,127,1024").replace(">.11",">.010001")
CPP=CPP.replace(">.11f",">.010001f")
def source(p):
    F,G,H,dc=coefficients(p)
    M=np.zeros((4,4));M[:2,:2]=F;M[:2,2]=G;M[2,3]=1
    E=expm(M/RATE);c=E[:2,3]*RATE;prev=E[:2,2]-c
    lines=["// BMC109 fixed authored linearized perturbation, not full nonlinear circuit.","fun route(input:real) {","  mem s0;","  mem s1;","  mem prior;"]
    for i in range(2):
        lines.append(f"  val n{i}="+expression([*E[i,:2],prev[i],c[i]],["s0","s1","prior","input"])+";")
    lines+=["  s0=n0;","  s1=n1;","  prior=input;"]
    for i,j in enumerate((2,3,4,8)):
        lines.append(f"  val o{i}="+expression(H[j],["n0","n1","input"])+";")
    return "\n".join(lines+["  return (o0,o1,o2,o3);","}",
        "fun process(x:real):real { val (a,b,c,d)=route(x); return d; }",
        "fun noteOn(note:int,velocity:int,channel:int) {}","fun noteOff(note:int,channel:int) {}",
        "fun controlChange(control:int,value:int,channel:int) {}"])+"\n"
def render(p,x):
    compiler=ROOT/"node_modules/.bin/vultc";s=source(p)
    with tempfile.TemporaryDirectory()as td:
        q=Path(td);(q/"Circuit.vult").write_text(s)
        js=subprocess.check_output([compiler,"-jscode",q/"Circuit.vult"],text=True,timeout=30)
        j=np.asarray(json.loads(subprocess.check_output(["node","-e",JS],input=json.dumps({"js":js,"x":x.tolist()}).encode(),timeout=30)))
        subprocess.run([compiler,"-ccode","-o","circuit","Circuit.vult"],cwd=q,check=True,capture_output=True,timeout=30)
        (q/"host.cpp").write_text(CPP)
        subprocess.run(["c++","-O2","-std=c++17","-ffp-contract=off","-I",str(ROOT/"plugins"),"circuit.cpp","host.cpp","-o","host"],cwd=q,check=True,capture_output=True,timeout=30)
        payload="".join(f"{v:.17g}\n"for v in x).encode()
        raw=subprocess.check_output([q/"host"],input=payload,timeout=30)
        if raw!=subprocess.check_output([q/"host"],input=payload,timeout=30):raise ValueError("Native replay differs")
        bad=subprocess.run([q/"host"],input=b".02\n",capture_output=True,timeout=30)
        if bad.returncode!=2 or bad.stdout:raise ValueError("Invalid input admitted")
        n=np.asarray([[float(v)for v in line.split()]for line in raw.decode().splitlines()])
    if j.shape!=(FRAMES,4)or n.shape!=j.shape or not np.isfinite(j).all()or not np.isfinite(n).all():raise ValueError("Incomplete host capture")
    return s,j,n
def measure():
    x=stimulus(.01);rows=[]
    for p in PROFILES:
        w=reference(p,x)[:,[2,3,4,8]];w-=w[0]
        s,j,n=render(p,x);ej=float(np.max(abs(j-w)));en=float(np.max(abs(n-w)))
        rows.append({"profile":p,"source_sha256":sha256(s.encode()).hexdigest(),"js_error_v":ej,"native_error_v":en,"js_pass":ej<=LIMIT,"native_pass":en<=LIMIT,
            "js_trace_sha256":sha256(j.astype("<f8").tobytes()).hexdigest(),"native_trace_sha256":sha256(n.astype("<f8").tobytes()).hexdigest()})
    return {"scope":"BMC109_fixed_linearized_two_capacitor_perturbation_Vult_JS_native",
        "rows":rows,"js_passes":sum(q["js_pass"]for q in rows),"native_passes":sum(q["native_pass"]for q in rows),
        "limit_v":LIMIT,"frames_per_case":FRAMES,"scalar_comparisons_per_host":len(rows)*FRAMES*4,
        "original_nonlinear_refusals_retained":2,"actual_fitted_transfer_or_plugin_qualified":False,"whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
