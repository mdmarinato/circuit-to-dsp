"""Actual generic Vult JS/C++ ideal loaded blend route; independent original analog bound."""
import argparse,json,random,subprocess,sys,tempfile
from hashlib import sha256
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from circuit2dsp.loaded_blend_profile import PROFILE_ID,VULT_SOURCE,validate_frame
from scripts.check_bmc062_loaded_blend import reference
PRIOR_SHA="a58ffc8686242c50a3cce65d3b2e5366a44c26d5aa3f4be3a09d857d5fbb22ac"
TOL=2e-6
SEED=659

def fixtures():
    frames=[]
    for f1 in (0.,.25,.5,.75,1.):
        for f2 in (0.,.25,.5,.75,1.):
            for j in range(4):
                frames.append([*(float(i==j)for i in range(4)),f1,f2])
    rng=random.Random(SEED)
    frames+= [[*(rng.uniform(-1,1)for _ in range(4)),rng.random(),rng.random()]for _ in range(1024)]
    frames+= [[0.,0.,0.,0.,0.,1.]]
    return [validate_frame(f)for f in frames]

JS_HOST=r"""
const {js,x}=JSON.parse(require('fs').readFileSync(0,'utf8')),e={};new Function(js).call(e);
function validate(f) {
 if(!Array.isArray(f)||f.length!==6||!f.every(Number.isFinite)||f.slice(0,4).some(v=>Math.abs(v)>1)||f.slice(4).some(v=>v<0||v>1))throw Error('scope');
}
function run(parts) {
 const c=e.Circuit_route_init(), y=[];let n=0;
 for(const m of parts)for(let j=0;j<m;j++){
 const f=x[n++];validate(f);e.Circuit_route(c,...f);
 y.push([e.Circuit_route_ret_0(c),e.Circuit_route_ret_1(c)]);
 } if(n!==x.length)throw Error('partition');return y;
}
const a=run([x.length]),b=run([1,127,512,x.length-640]);
if(JSON.stringify(a)!==JSON.stringify(b)||JSON.stringify(a)!==JSON.stringify(run([x.length])))throw Error('continuity');
let rejected=0;for(const f of [[0,0,0,0,-.1,.5],[Infinity,0,0,0,.5,.5],[0,0,0,0,.5,1.1],[2,0,0,0,.5,.5],[0,0]]){try{validate(f)}catch{rejected++}}
if(rejected!==5)throw Error('scope failure');
console.log(JSON.stringify({a,rejected}));
"""
NATIVE_HOST=r"""
#include <iostream>
#include <iomanip>
#include <cmath>
#include "circuit.h"
int main(){
 Circuit_route_type c; Circuit_route_init(c);
 float a,b,d,e,f,g; int count=0;
 while(std::cin>>a>>b>>d>>e>>f>>g){
  if(!std::isfinite(a)||!std::isfinite(b)||!std::isfinite(d)||!std::isfinite(e)||!std::isfinite(f)||!std::isfinite(g)||
    std::fabs(a)>1||std::fabs(b)>1||std::fabs(d)>1||std::fabs(e)>1||f<0||f>1||g<0||g>1)return 2;
  Circuit_route(c,a,b,d,e,f,g);
  std::cout<<std::setprecision(9)<<Circuit_route_ret_0(c)<<" "<<Circuit_route_ret_1(c)<<"\n";count++;
 }
 return count>0&&std::cin.eof()?0:2;
}
"""

def measure():
    prior=(ROOT/"database/source-revision-audits/bmc062-loaded-blend-656.json").read_bytes()
    if sha256(prior).hexdigest()!=PRIOR_SHA:raise ValueError("Earlier analog reference identity differs")
    x=fixtures()
    expect=np.asarray([[reference(f1,0,100000,(l1,r1))[4],reference(f2,0,100000,(l2,r2))[4]]for l1,r1,l2,r2,f1,f2 in x])
    compiler=ROOT/"node_modules/.bin/vultc"
    with tempfile.TemporaryDirectory()as tmp:
        p=Path(tmp);(p/"Circuit.vult").write_text(VULT_SOURCE)
        js=subprocess.check_output([compiler,"-jscode",p/"Circuit.vult"],text=True,timeout=30)
        j=json.loads(subprocess.check_output(["node","-e",JS_HOST],input=json.dumps({"js":js,"x":x}).encode(),timeout=30))
        subprocess.run([compiler,"-ccode","-o","circuit","Circuit.vult"],cwd=p,check=True,capture_output=True,timeout=30)
        (p/"host.cpp").write_text(NATIVE_HOST)
        subprocess.run(["c++","-O2","-std=c++17","-ffp-contract=off","-I",str(ROOT/"plugins"),"circuit.cpp","host.cpp","-o","host"],
                       cwd=p,check=True,capture_output=True,timeout=30)
        payload="".join(" ".join(f"{v:.17g}"for v in row)+"\n"for row in x).encode()
        raw=subprocess.check_output([p/"host"],input=payload,timeout=30)
        if raw!=subprocess.check_output([p/"host"],input=payload,timeout=30):raise ValueError("Native repeat mismatch")
        invalid=subprocess.run([p/"host"],input=b"0 0 0 0 -0.1 0.5\n",capture_output=True,timeout=30)
        if invalid.returncode!=2 or invalid.stdout:raise ValueError("Native scope refusal failed")
        native=np.asarray([[float(v)for v in line.split()]for line in raw.decode().splitlines()])
        jsout=np.asarray(j["a"])
    if jsout.shape!=expect.shape or native.shape!=expect.shape or not np.isfinite(native).all()or not np.isfinite(jsout).all():
        raise ValueError("Incomplete host output")
    ej=float(np.max(abs(jsout-expect)));en=float(np.max(abs(native-expect)))
    basis=len(x)-1025
    silent=all(jsout[i,1 if i%4<2 else 0]==0 and native[i,1 if i%4<2 else 0]==0 for i in range(basis))
    return {"scope":"generic_ideal_loaded_blend_4in_2out_actual_compiled_hosts_fixed_load",
            "profile_id":PROFILE_ID,"source_sha256":sha256(VULT_SOURCE.encode()).hexdigest(),"prior_analog_receipt_sha256":PRIOR_SHA,
            "frames":len(x),"scalar_comparisons":int(expect.size),"limit_V":TOL,
            "actual_JS_max_error_V":ej,"actual_native_max_error_V":en,
            "JS_repeat_and_partition_exact":True,"native_repeat_exact":True,"basis_isolation_exact":silent,
            "JS_invalid_controls_refused":j["rejected"],"native_invalid_control_refused":True,
            "pass":ej<=TOL and en<=TOL and silent,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

if __name__=="__main__":
    print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
