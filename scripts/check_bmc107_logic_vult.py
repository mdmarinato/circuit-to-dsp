"""Compiled conditional six-output logic for admitted strong raw-level words."""
import itertools
import json
import subprocess
import sys
import tempfile
from hashlib import sha256
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
SOURCE="""// Conditional ideal decisions after explicit raw-level qualification.
fun route(a:real,b:real) {
  val x=if(a>0.0) then 1.0 else 0.0;
  val y=if(b>0.0) then 1.0 else 0.0;
  return (x,y,x*y,x*(1.0-y),(1.0-x)*y,(1.0-x)*(1.0-y));
}
fun process(x:real):real { val (a,b,c,d,e,f)=route(x,x); return c; }
fun noteOn(note:int,velocity:int,channel:int) {}
fun noteOff(note:int,channel:int) {}
fun controlChange(control:int,value:int,channel:int) {}
"""
JS=r"""
const {js,x}=JSON.parse(require('fs').readFileSync(0,'utf8')),api={};new Function(js).call(api);
function run(parts){const c=api.Circuit_route_init(),out=[];let j=0;
for(const n of parts)for(let i=0;i<n;i++){const v=x[j++];if(v.length!==2||v.some(k=>!Number.isFinite(k)))throw Error('scope');
const [a,b]=v.map(Math.abs);if(!((Math.abs(a-.6)<1e-12&&Math.abs(b-.65)<1e-12)||(Math.abs(a-.9)<1e-12&&Math.abs(b-.9)<1e-12)))throw Error('scope');
api.Circuit_route(c,...v);out.push(Array.from({length:6},(_,k)=>api['Circuit_route_ret_'+k](c)));}
if(j!==x.length)throw Error('length');return out;}
const a=run([x.length]);if(JSON.stringify(a)!==JSON.stringify(run([1,127,2048,x.length-2176]))||JSON.stringify(a)!==JSON.stringify(run([x.length])))throw Error('repeat');
console.log(JSON.stringify(a));
"""
CPP=r"""
#include <cmath>
#include <iostream>
#include "circuit.h"
int main(){Circuit_route_type c;Circuit_route_init(c);float a,b;
while(std::cin>>a){if(!(std::cin>>b))return 2;
if(!std::isfinite(a)||!std::isfinite(b))return 2;
float x=std::fabs(a),y=std::fabs(b);if(!((x==.6f&&y==.65f)||(x==.9f&&y==.9f)))return 2;
Circuit_route(c,a,b);
std::cout<<Circuit_route_ret_0(c)<<" "<<Circuit_route_ret_1(c)<<" "<<Circuit_route_ret_2(c)<<" "<<Circuit_route_ret_3(c)<<" "<<Circuit_route_ret_4(c)<<" "<<Circuit_route_ret_5(c)<<"\n";}
return std::cin.eof()?0:2;}
"""
def measure():
    raw=(ROOT/"database/source-revision-audits/bmc107-shockley-logic-994.json").read_bytes()
    r=json.loads(raw);strong=[q for q in r["rows"]if min(abs(x)for x in q["raw_v"])>=.6*q["rail_v"]-1e-12]
    if len(strong)!=16 or not all(q["logic_pass"]for q in strong):raise ValueError("Strong admitted reference differs")
    rows=[]
    compiler=ROOT/"node_modules/.bin/vultc"
    with tempfile.TemporaryDirectory()as td:
        p=Path(td);(p/"Circuit.vult").write_text(SOURCE)
        js=subprocess.check_output([compiler,"-jscode",p/"Circuit.vult"],text=True,timeout=30)
        subprocess.run([compiler,"-ccode","-o","circuit","Circuit.vult"],cwd=p,check=True,capture_output=True,timeout=30)
        (p/"host.cpp").write_text(CPP)
        subprocess.run(["c++","-O2","-std=c++17","-ffp-contract=off","-I",str(ROOT/"plugins"),"circuit.cpp","host.cpp","-o","host"],cwd=p,check=True,capture_output=True,timeout=30)
        for rail in (12.,15.):
            q=[v for v in strong if v["rail_v"]==rail];x=np.tile(np.asarray([np.array(v["raw_v"])/rail for v in q]),(512,1))
            want=np.tile(np.asarray([[int(v["raw_v"][0]>0),int(v["raw_v"][1]>0),*map(int,v["actual_decisions"])]for v in q]),(512,1))
            j=np.asarray(json.loads(subprocess.check_output(["node","-e",JS],input=json.dumps({"js":js,"x":x.tolist()}).encode(),timeout=30)))
            payload="".join(" ".join(str(v)for v in row)+"\n"for row in x).encode()
            c_raw=subprocess.check_output([p/"host"],input=payload,timeout=30)
            if c_raw!=subprocess.check_output([p/"host"],input=payload,timeout=30):raise ValueError("Native repeat differs")
            c=np.asarray([[float(v)for v in l.split()]for l in c_raw.decode().splitlines()])
            rows.append({"rail_v":rail,"frames":len(x),"js_exact":bool(np.array_equal(j,want)),"native_exact":bool(np.array_equal(c,want)),
                         "js_trace_sha256":sha256(j.astype("<f8").tobytes()).hexdigest(),"native_trace_sha256":sha256(c.astype("<f8").tobytes()).hexdigest()})
        bad=[]
        for x in (b"0 .9\n",b".03 -.02\n",b"1.01 -1\n",b".5 .5\n"):
            t=subprocess.run([p/"host"],input=x,capture_output=True,timeout=30);bad.append(t.returncode==2 and not t.stdout)
    return {"scope":"BMC107_admitted_strong_raw_state_compiled_conditional_six_ideal_decisions",
        "source_sha256":sha256(SOURCE.encode()).hexdigest(),"prior_shockley_sha256":sha256(raw).hexdigest(),
        "rows":rows,"scalar_comparisons_per_host":sum(q["frames"]*6 for q in rows),"native_refusal_controls":sum(bad),
        "prior_weak_swing_logic_refusals_retained":12,"actual_comparator_output_levels_and_timing_qualified":False,"whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
