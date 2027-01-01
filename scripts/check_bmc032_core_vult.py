"""Fixed conditional BMC032 FOH core generated as Vult JS and native C++."""
import argparse
import itertools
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
from scripts.check_bmc032_intake import pinned
from scripts.check_bmc032_dual_gang import parameters
from scripts.check_bmc032_core_transient import PAIRS,RES,RATE,FRAMES,stimulus,reference
from scripts.check_ideal_hp_loop_runtime import JS,CPP,expression

LIMIT=2e-5
def coefficients(pair,res):
    alpha,beta,kb,kl,_,_=parameters(pair,res)
    M=np.array([[-beta*kb,kb,-alpha*kb,0.],[-kl,0.,0.,0.],[0.,0.,0.,1.],[0.,0.,0.,0.]])
    E=expm(M/RATE);current=E[:2,3]*RATE;previous=E[:2,2]-current
    return E[:2,:2],previous,current,alpha,beta

def source(pair,res):
    m,p,c,alpha,beta=coefficients(pair,res)
    lines=["// Conditional fixed ideal bandpass core, not hardware.","fun route(input:real) {","  mem bp;","  mem lp;","  mem prior;"]
    for i,n in enumerate(("nb","nl")):
        lines.append(f"  val {n}="+expression([*m[i],p[i],c[i]],["bp","lp","prior","input"])+";")
    lines += ["  bp=nb;","  lp=nl;","  prior=input;",
              "  val plus="+expression([alpha/2,beta/2],["input","nb"])+";",
              "  val diff=2.0*plus-nl;","  return (plus,diff,nb,nl);","}",
              "fun process(x:real):real { val (a,b,c,d)=route(x); return c; }",
              "fun noteOn(note:int,velocity:int,channel:int) {}","fun noteOff(note:int,channel:int) {}",
              "fun controlChange(control:int,value:int,channel:int) {}"]
    return "\n".join(lines)+"\n"

def render(pair,res,kind):
    x=stimulus(kind);compiler=ROOT/"node_modules/.bin/vultc";s=source(pair,res)
    with tempfile.TemporaryDirectory()as td:
        p=Path(td);(p/"Circuit.vult").write_text(s)
        js=subprocess.check_output([compiler,"-jscode",p/"Circuit.vult"],text=True,timeout=30)
        j=np.asarray(json.loads(subprocess.check_output(["node","-e",JS],input=json.dumps({"js":js,"x":x.tolist()}).encode(),timeout=30)))
        subprocess.run([compiler,"-ccode","-o","circuit","Circuit.vult"],cwd=p,check=True,capture_output=True,timeout=30)
        (p/"host.cpp").write_text(CPP)
        subprocess.run(["c++","-O2","-std=c++17","-ffp-contract=off","-I",str(ROOT/"plugins"),"circuit.cpp","host.cpp","-o","host"],cwd=p,check=True,capture_output=True,timeout=30)
        payload="".join(f"{v:.17g}\n"for v in x).encode();raw=subprocess.check_output([p/"host"],input=payload,timeout=30)
        if raw!=subprocess.check_output([p/"host"],input=payload,timeout=30):raise ValueError("Native replay differs")
        bad=subprocess.run([p/"host"],input=b".5\n",capture_output=True,timeout=30)
        if bad.returncode!=2 or bad.stdout:raise ValueError("Out-of-scope native input accepted")
        cpp=np.asarray([[float(v)for v in line.split()]for line in raw.decode().splitlines()])
    if j.shape!=(FRAMES,4)or cpp.shape!=j.shape or not np.isfinite(j).all()or not np.isfinite(cpp).all():raise ValueError("Host output incomplete")
    return s,j,cpp
def measure(directory):
    d=pinned(directory);rows=[]
    for pair,res,kind in itertools.product(PAIRS,RES,("pulse","multitone")):
        x=stimulus(kind);want=reference(pair,res,x);s,j,c=render(pair,res,kind)
        je=float(np.max(abs(j-want)));ce=float(np.max(abs(c-want)))
        rows.append({"forced_gang_pair":pair,"resonance_electrical_fraction":res,"stimulus":kind,
                     "source_sha256":sha256(s.encode()).hexdigest(),"js_trace_sha256":sha256(j.astype("<f8").tobytes()).hexdigest(),
                     "native_trace_sha256":sha256(c.astype("<f8").tobytes()).hexdigest(),"js_error_v":je,"native_error_v":ce,
                     "js_pass":je<=LIMIT,"native_pass":ce<=LIMIT})
    return {"scope":"BMC032_conditional_FOH_core_fixed_Vult_JS_native_runtime",
            "original_source_sha256":sha256(d["documentation.pdf"]).hexdigest(),"rows":rows,"frames_per_case":FRAMES,"rate_hz":RATE,
            "limit_v":LIMIT,"js_passes":sum(r["js_pass"]for r in rows),"native_passes":sum(r["native_pass"]for r in rows),
            "compiled_fixed_core_not_full_signal_or_physical":True,"actual_plugin_realtime_or_hardware_qualified":False,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),sort_keys=True,separators=(",",":"),allow_nan=False))
