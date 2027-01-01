"""Compile a generic fixed affine four-output ideal route; never certify hardware."""
import json
import subprocess
import sys
import tempfile
from fractions import Fraction
from hashlib import sha256
from pathlib import Path

import numpy as np

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_bmc041_four_outputs import reference
PRIOR="88204c793b39e6a0646db015d5d54ddb2e47574c21023f8895f608338f10c571"
RATE=48000
FRAMES=4096
JS_LIMIT=1e-7
FLOAT_LIMIT=2e-6

def profiles():
    raw=(ROOT/"database/source-revision-audits/bmc041-bounded-envelope-792.json").read_bytes()
    if sha256(raw).hexdigest()!=PRIOR:raise ValueError("Exact envelope differs")
    return json.loads(raw)["rows"]

def source(row):
    if not row["strictly_inside_ideal_rails_for_entire_box"]:raise ValueError("Refused envelope")
    c=[[float(Fraction(v))for v in co]for co in row["output_coefficients"][-4:]]
    terms=[f"({a:.17e})+({b:.17e})*main+({d:.17e})*cv"for a,b,d in c]
    return "// Generic fixed affine reference; not a device or a clipper.\nfun route(main:real,cv:real) {\n"+"\n".join(f"  val o{i}={x};"for i,x in enumerate(terms))+"""
  return (o0,o1,o2,o3);
}
fun process(x:real):real { val (a,b,c,d)=route(x,0.0);return a; }
fun noteOn(note:int,velocity:int,channel:int) {}
fun noteOff(note:int,channel:int) {}
fun controlChange(control:int,value:int,channel:int) {}
"""

def stimulus():
    t=np.arange(FRAMES)/RATE
    x=np.column_stack([.6*np.sin(2*np.pi*73*t)+.4*np.cos(2*np.pi*659*t),.8*np.sin(2*np.pi*131*t)-.2*np.cos(2*np.pi*371*t)])
    x[:4]=[[-1,-1],[-1,1],[1,-1],[1,1]]
    return x

JS=r"""
const {js,x}=JSON.parse(require('fs').readFileSync(0,'utf8')),api={};new Function(js).call(api);
function run(parts){const c=api.Circuit_route_init(),out=[];let i=0;
for(const n of parts)for(let j=0;j<n;j++){const f=x[i++];
if(!Array.isArray(f)||f.length!==2||!f.every(v=>Number.isFinite(v)&&Math.abs(v)<=1))throw Error('scope');
api.Circuit_route(c,...f);out.push(Array.from({length:4},(_,k)=>api['Circuit_route_ret_'+k](c)));}
if(i!==x.length)throw Error('partition');return out;}
const a=run([x.length]);if(JSON.stringify(a)!==JSON.stringify(run([1,127,x.length-128]))||JSON.stringify(a)!==JSON.stringify(run([x.length])))throw Error('repeat');
console.log(JSON.stringify(a));
"""
CPP=r"""
#include <iostream>
#include <iomanip>
#include <cmath>
#include "circuit.h"
int main(){ Circuit_route_type c;Circuit_route_init(c);float a,b;
while(std::cin>>a){if(!(std::cin>>b)||!std::isfinite(a)||!std::isfinite(b)||std::fabs(a)>1||std::fabs(b)>1)return 2;
Circuit_route(c,a,b);std::cout<<std::setprecision(9)<<Circuit_route_ret_0(c)<<" "<<Circuit_route_ret_1(c)<<" "<<Circuit_route_ret_2(c)<<" "<<Circuit_route_ret_3(c)<<"\n";}
return std::cin.eof()?0:2;}
"""

def render(row,x):
    if x.ndim!=2 or x.shape[1]!=2 or len(x)<128 or not np.isfinite(x).all() or np.max(abs(x))>1:raise ValueError("Invalid bounded engineering frames")
    compiler=ROOT/"node_modules/.bin/vultc"
    with tempfile.TemporaryDirectory()as td:
        p=Path(td);(p/"Circuit.vult").write_text(source(row))
        js=subprocess.check_output([compiler,"-jscode",p/"Circuit.vult"],text=True,timeout=30)
        j=np.asarray(json.loads(subprocess.check_output(["node","-e",JS],input=json.dumps({"js":js,"x":x.tolist()}).encode(),timeout=30)))
        subprocess.run([compiler,"-ccode","-o","circuit","Circuit.vult"],cwd=p,check=True,capture_output=True,timeout=30)
        (p/"host.cpp").write_text(CPP)
        subprocess.run(["c++","-O2","-std=c++17","-ffp-contract=off","-I",str(ROOT/"plugins"),"circuit.cpp","host.cpp","-o","host"],cwd=p,check=True,capture_output=True,timeout=30)
        payload="".join(" ".join(f"{v:.17g}"for v in line)+"\n"for line in x).encode()
        raw=subprocess.check_output([p/"host"],input=payload,timeout=30)
        if raw!=subprocess.check_output([p/"host"],input=payload,timeout=30):raise ValueError("Native repeat differs")
        bad=subprocess.run([p/"host"],input=b"0 1.5\n",capture_output=True,timeout=30)
        if bad.returncode!=2 or bad.stdout:raise ValueError("Native range guard escaped")
        c=np.asarray([[float(v)for v in line.split()]for line in raw.decode().splitlines()])
    if j.shape!=(len(x),4)or c.shape!=j.shape or not np.isfinite(j).all()or not np.isfinite(c).all():raise ValueError("Incomplete outputs")
    return j,c

def oracle(row,x):
    return np.asarray([reference(row["rail_v"],row["electrical_fractions"],line,row["main_source_ohm"],row["receiver_loads_ohm"])[0][-4:]for line in x])

def measure():
    x=stimulus();rows=[];refused=[]
    for i,r in enumerate(profiles()):
        if not r["strictly_inside_ideal_rails_for_entire_box"]:
            refused.append(i);continue
        j,c=render(r,x);want=oracle(r,x)
        ej=float(np.max(abs(j-want)));ec=float(np.max(abs(c-want)))
        rows.append({"profile_index":i,"source_sha256":sha256(source(r).encode()).hexdigest(),"js_max_error_v":ej,"native_max_error_v":ec,
                     "js_trace_sha256":sha256(j.astype("<f8").tobytes()).hexdigest(),"native_trace_sha256":sha256(c.astype("<f8").tobytes()).hexdigest(),
                     "js_pass":ej<=JS_LIMIT,"native_pass":ec<=FLOAT_LIMIT})
    return {"scope":"generic_static_finite_ideal_spreader_four_independent_outputs_actual_Vult_JS_native",
            "prior_receipt_sha256":PRIOR,"prior_rail_refusals_retained":22,"prior_numeric_refusals_retained":1,
            "rate_hz":RATE,"frames_per_profile":FRAMES,"scalar_comparisons_per_host":len(rows)*FRAMES*4,
            "js_limit_v":JS_LIMIT,"native_float32_limit_v":FLOAT_LIMIT,"rows":rows,"refused_profile_indices":refused,
            "js_passes":sum(r["js_pass"]for r in rows),"native_passes":sum(r["native_pass"]for r in rows),
            "JS_repeat_partition_exact":True,"native_repeat_exact":True,
            "actual_TL07xx_and_headroom_qualified":False,"plugin_ABI_qualified":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

if __name__=="__main__":
    print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
