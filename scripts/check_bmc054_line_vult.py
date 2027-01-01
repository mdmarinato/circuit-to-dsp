"""Two line outputs from four fixed ideal input routes in actual Vult hosts."""
import json
import sys
import subprocess
import tempfile
from hashlib import sha256
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_bmc054_line_mix import reference,deck,spice,PROBES,PROFILES,LOADS
from scripts.check_ideal_hp_loop_runtime import expression
RATE=48000
FRAMES=4096
JL=1e-7
CL=2e-6
JS=r"""
const {js,x}=JSON.parse(require('fs').readFileSync(0,'utf8')),api={}; new Function(js).call(api);
function run(parts){ const c=api.Circuit_route_init(),out=[];let k=0;
 for(const n of parts)for(let i=0;i<n;i++){
  const v=x[k++];if(v.length!==4||v.some(a=>!Number.isFinite(a)||Math.abs(a)>1))throw Error('scope');
  api.Circuit_route(c,...v);out.push([api.Circuit_route_ret_0(c),api.Circuit_route_ret_1(c)]);
 }if(k!==x.length)throw Error('length');return out;}
const a=run([x.length]);if(JSON.stringify(a)!==JSON.stringify(run([1,127,1024,x.length-1152]))||JSON.stringify(a)!==JSON.stringify(run([x.length])))throw Error('repeat');
console.log(JSON.stringify(a));
"""
CPP=r"""
#include <iostream>
#include <iomanip>
#include <cmath>
#include "circuit.h"
int main(){Circuit_route_type c;Circuit_route_init(c);float a,b,d,e;
 while(std::cin>>a>>b>>d>>e){
  if(!std::isfinite(a)||!std::isfinite(b)||!std::isfinite(d)||!std::isfinite(e)||std::fabs(a)>1||std::fabs(b)>1||std::fabs(d)>1||std::fabs(e)>1)return 2;
  Circuit_route(c,a,b,d,e);std::cout<<std::setprecision(9)<<Circuit_route_ret_0(c)<<" "<<Circuit_route_ret_1(c)<<"\n";}
 return std::cin.eof()?0:2;}
"""
def stimulus():
    t=np.arange(FRAMES)/RATE
    return np.column_stack([.3*np.sin(2*np.pi*f*t)+.07*np.cos(2*np.pi*(f+311)*t)for f in (173,437,997,3001)])

def source(profile,loads):
    basis=np.asarray([reference(profile,v,loads)[-2:]for v in np.eye(4)])
    names=["a","b","d","e"]
    return "\n".join(["// Conditional fixed BMC054 line path, not hardware.","fun route(a:real,b:real,d:real,e:real) {",
        "  val l="+expression(basis[:,0],names)+";","  val r="+expression(basis[:,1],names)+";","  return (l,r);","}",
        "fun process(x:real):real { val (a,b)=route(x,0.0,0.0,0.0); return a; }",
        "fun noteOn(note:int,velocity:int,channel:int) {}","fun noteOff(note:int,channel:int) {}","fun controlChange(control:int,value:int,channel:int) {}",""])

def render(profile,loads,x):
    if x.ndim!=2 or x.shape[1]!=4 or not np.isfinite(x).all()or np.max(abs(x))>1:raise ValueError("Invalid bounded frames")
    s=source(profile,loads);compiler=ROOT/"node_modules/.bin/vultc"
    with tempfile.TemporaryDirectory()as td:
        p=Path(td);(p/"Circuit.vult").write_text(s)
        js=subprocess.check_output([compiler,"-jscode",p/"Circuit.vult"],text=True,timeout=30)
        j=np.asarray(json.loads(subprocess.check_output(["node","-e",JS],input=json.dumps({"js":js,"x":x.tolist()}).encode(),timeout=30)))
        subprocess.run([compiler,"-ccode","-o","circuit","Circuit.vult"],cwd=p,check=True,capture_output=True,timeout=30)
        (p/"host.cpp").write_text(CPP);subprocess.run(["c++","-O2","-std=c++17","-ffp-contract=off","-I",str(ROOT/"plugins"),"circuit.cpp","host.cpp","-o","host"],cwd=p,check=True,capture_output=True,timeout=30)
        payload="".join(" ".join(f"{v:.17g}"for v in row)+"\n"for row in x).encode()
        raw=subprocess.check_output([p/"host"],input=payload,timeout=30)
        if raw!=subprocess.check_output([p/"host"],input=payload,timeout=30):raise ValueError("Native replay differs")
        bad=subprocess.run([p/"host"],input=b"0 0 0 1.5\n",capture_output=True,timeout=30)
        if bad.returncode!=2 or bad.stdout:raise ValueError("Out-of-range native accepted")
        c=np.asarray([[float(v)for v in line.split()]for line in raw.decode().splitlines()])
    if j.shape!=(len(x),2)or c.shape!=j.shape or not np.isfinite(j).all()or not np.isfinite(c).all():raise ValueError("Incomplete output")
    return s,j,c

def measure():
    x=stimulus();rows=[]
    for i,profile in enumerate(PROFILES):
        loads=LOADS[i%len(LOADS)];s,j,c=render(profile,loads,x)
        basis=np.asarray([spice(deck(profile,v,loads),PROBES)[-2:]for v in np.eye(4)])
        target=x@basis;ej=float(np.max(abs(j-target)));ec=float(np.max(abs(c-target)))
        rows.append({"profiles":profile,"loads_ohm":loads,"spice_basis":basis.tolist(),
                     "source_sha256":sha256(s.encode()).hexdigest(),"js_trace_sha256":sha256(j.astype("<f8").tobytes()).hexdigest(),
                     "native_trace_sha256":sha256(c.astype("<f8").tobytes()).hexdigest(),
                     "js_spice_error_v":ej,"native_spice_error_v":ec,"js_pass":ej<=JL,"native_pass":ec<=CL})
    return {"scope":"BMC054_four_input_two_line_compiled_finite_ideal_Vult_against_SPICE_DC_basis",
            "rows":rows,"js_passes":sum(r["js_pass"]for r in rows),"native_passes":sum(r["native_pass"]for r in rows),
            "frames_per_profile":FRAMES,"rate_hz":RATE,"scalar_comparisons_per_host":len(rows)*FRAMES*2,
            "js_limit_v":JL,"native_limit_v":CL,"actual_TL074_headphone_or_plugin_qualified":False,"whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
