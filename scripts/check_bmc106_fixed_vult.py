"""Conditional fixed-profile compiled Vult JS and native C++ capacitor state."""
import json
import subprocess
import sys
import tempfile
from fractions import Fraction as F
from hashlib import sha256
from pathlib import Path
import numpy as np
from scipy.linalg import expm
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_bmc106_ideal_stability import classify,polynomial
from scripts.check_bmc106_finite_ac import A,B
from scripts.check_bmc106_pulse_transient import PROFILES,RATE,FRAMES,reference,stimulus
from scripts.check_ideal_hp_loop_runtime import JS,CPP,expression
LIMIT=2e-5
LOAD=100000.
def coefficients(p):
    if classify(*polynomial(*(F(str(x))for x in p)))!="stable":raise ValueError("Original ideal profile refused")
    g1,g2,f=p;t1=(1000+500000*g1)*1e-6;t2=(1000+500000*g2)*1e-6;k=A/(1+A/2)*(33000+100000*f)/133000
    M=np.array([[-1/t1,-k*B/t1,B/t1,0.],[B/t2,(B*B*k-1)/t2,0.,0.],[0.,0.,0.,1.],[0.,0.,0.,0.]])
    E=expm(M/RATE);c=E[:2,3]*RATE;prev=E[:2,2]-c
    out=np.array([[1,k*B],[0,1],[0,k*B],[0,B*LOAD/(1000+LOAD)]])
    return E[:2,:2],prev,c,out
def source(p):
    m,prev,c,out=coefficients(p)
    lines=["// Fixed stable conditional profile, not a physical circuit.","fun route(input:real) {","  mem s0;","  mem s1;","  mem prior;"]
    for i in range(2):
        lines.append(f"  val n{i}="+expression([*m[i],prev[i],c[i]],["s0","s1","prior","input"])+";")
    lines+=["  s0=n0;","  s1=n1;","  prior=input;"]
    for i in range(4):
        lines.append(f"  val o{i}="+expression(out[i],["n0","n1"])+";")
    return "\n".join(lines+["  return (o0,o1,o2,o3);","}",
        "fun process(x:real):real { val (a,b,c,d)=route(x); return d; }",
        "fun noteOn(note:int,velocity:int,channel:int) {}","fun noteOff(note:int,channel:int) {}",
        "fun controlChange(control:int,value:int,channel:int) {}"])+"\n"
def render(p,x):
    s=source(p);compiler=ROOT/"node_modules/.bin/vultc"
    with tempfile.TemporaryDirectory()as td:
        q=Path(td);(q/"Circuit.vult").write_text(s)
        js=subprocess.check_output([compiler,"-jscode",q/"Circuit.vult"],text=True,timeout=30)
        j=np.asarray(json.loads(subprocess.check_output(["node","-e",JS],input=json.dumps({"js":js,"x":x.tolist()}).encode(),timeout=30)))
        subprocess.run([compiler,"-ccode","-o","circuit","Circuit.vult"],cwd=q,check=True,capture_output=True,timeout=30)
        (q/"host.cpp").write_text(CPP)
        subprocess.run(["c++","-O2","-std=c++17","-ffp-contract=off","-I",str(ROOT/"plugins"),
            "circuit.cpp","host.cpp","-o","host"],cwd=q,check=True,capture_output=True,timeout=30)
        payload="".join(f"{v:.17g}\n"for v in x).encode();raw=subprocess.check_output([q/"host"],input=payload,timeout=30)
        if raw!=subprocess.check_output([q/"host"],input=payload,timeout=30):raise ValueError("Native replay differs")
        bad=subprocess.run([q/"host"],input=b".5\n",capture_output=True,timeout=30)
        if bad.returncode!=2 or bad.stdout:raise ValueError("Out-of-scope native voltage accepted")
        n=np.asarray([[float(v)for v in line.split()]for line in raw.decode().splitlines()])
    if j.shape!=(len(x),4)or n.shape!=j.shape or not np.isfinite(j).all()or not np.isfinite(n).all():raise ValueError("Incomplete outputs")
    return s,j,n
def measure():
    x=stimulus()*.5;rows=[]
    for p in PROFILES:
        w=reference(x,p,LOAD)[:,[0,1,3,4]]
        s,j,n=render(p,x)
        ej=float(np.max(abs(j-w)));en=float(np.max(abs(n-w)))
        rows.append({"profile":p,"source_sha256":sha256(s.encode()).hexdigest(),"js_error_v":ej,"native_error_v":en,
            "js_pass":ej<=LIMIT,"native_pass":en<=LIMIT,"js_trace_sha256":sha256(j.astype("<f8").tobytes()).hexdigest(),
            "native_trace_sha256":sha256(n.astype("<f8").tobytes()).hexdigest()})
    refusals=0
    for p in ((0,0,1),(1,0,1)):
        try:source(p)
        except ValueError:refusals+=1
    return {"scope":"BMC106_fixed_conditional_capacitor_state_compiled_Vult_JS_native","rows":rows,"rate_hz":RATE,
        "frames_per_case":FRAMES,"scalar_comparisons_per_host":len(rows)*FRAMES*4,"limit_v":LIMIT,
        "js_passes":sum(q["js_pass"]for q in rows),"native_passes":sum(q["native_pass"]for q in rows),
        "refusal_controls":refusals,"original_ideal_refusals_retained":31,"actual_plugin_and_hardware_qualified":False,
        "whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
