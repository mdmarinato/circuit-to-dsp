"""Actual Vult JS/native ideal differential matched coupling FOH profile diagnostics."""
import json,math,subprocess,sys,tempfile
from hashlib import sha256
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_bmc047_differential_transient import reference,stimulus,RATE,DIFF_LOADS,FRAMES
PRIOR_SHA="75dffc6adaf9c6a9426ada4f1832e21262deceec1a88b9b3d16ce7838b9bb56d"
LIMIT=2e-5

def source(load):
    if load not in DIFF_LOADS:raise ValueError("Unreviewed fixed load")
    half=load/2;equiv=1/(1/10000+1/(1000+half));tau=equiv*5e-6
    dt=1/RATE;one_minus=-math.expm1(-dt/tau)
    a=1-one_minus;b0=1-tau*one_minus/dt;b1=one_minus-b0;k=half/(1000+half)
    return f"""// Generic ideal matched differential passive profile, fixed {load:g} ohm differential load.
fun route(x:real) {{
  mem lp;
  mem prev;
  val next = {a:.17e} * lp + {b0:.17e} * x + {b1:.17e} * prev;
  lp = next;
  prev = x;
  val p = {k:.17e} * (x-next);
  return (p,0.0-p);
}}
fun process(x:real):real {{ val (a,b)=route(x); return a; }}
fun noteOn(note:int,velocity:int,channel:int) {{}}
fun noteOff(note:int,channel:int) {{}}
fun controlChange(control:int,value:int,channel:int) {{}}
"""

JS=r"""
const {js,x}=JSON.parse(require('fs').readFileSync(0,'utf8')),e={};new Function(js).call(e);
function run(parts){const ctx=e.Circuit_route_init(),out=[];let i=0;for(const n of parts)for(let j=0;j<n;j++){
e.Circuit_route(ctx,x[i++]);out.push([e.Circuit_route_ret_0(ctx),e.Circuit_route_ret_1(ctx)]);
}if(i!==x.length)throw Error('partition');return out;}
const a=run([x.length]),b=run([1,127,4096,x.length-4224]);
if(JSON.stringify(a)!==JSON.stringify(b)||JSON.stringify(a)!==JSON.stringify(run([x.length])))throw Error('reset or partition');
console.log(JSON.stringify(a));
"""
CPP=r"""
#include <iostream>
#include <iomanip>
#include <cmath>
#include "circuit.h"
int main(){Circuit_route_type ctx;Circuit_route_init(ctx);float x;while(std::cin>>x){
 if(!std::isfinite(x)||std::fabs(x)>.1f)return 2;
 Circuit_route(ctx,x);std::cout<<std::setprecision(9)<<Circuit_route_ret_0(ctx)<<" "<<Circuit_route_ret_1(ctx)<<"\n";}
 return std::cin.eof()?0:2;}
"""
def render(code,x):
    compiler=ROOT/"node_modules/.bin/vultc"
    with tempfile.TemporaryDirectory()as tmp:
        p=Path(tmp);(p/"Circuit.vult").write_text(code)
        js=subprocess.check_output([compiler,"-jscode",p/"Circuit.vult"],text=True,timeout=30)
        j=np.asarray(json.loads(subprocess.check_output(["node","-e",JS],input=json.dumps({"js":js,"x":x.tolist()}).encode(),timeout=30)))
        subprocess.run([compiler,"-ccode","-o","circuit","Circuit.vult"],cwd=p,check=True,capture_output=True,timeout=30)
        (p/"host.cpp").write_text(CPP)
        subprocess.run(["c++","-O2","-std=c++17","-ffp-contract=off","-I",str(ROOT/"plugins"),"circuit.cpp","host.cpp","-o","host"],
                       cwd=p,check=True,capture_output=True,timeout=30)
        payload="".join(f"{v:.17g}\n"for v in x).encode()
        raw=subprocess.check_output([p/"host"],input=payload,timeout=30)
        if raw!=subprocess.check_output([p/"host"],input=payload,timeout=30):raise ValueError("Native reset changed")
        c=np.asarray([[float(v)for v in line.split()]for line in raw.decode().splitlines()])
    if j.shape!=(len(x),2)or c.shape!=j.shape or not np.isfinite(j).all()or not np.isfinite(c).all():raise ValueError("Host outputs incomplete")
    return j,c

def measure():
    prior=(ROOT/"database/source-revision-audits/bmc047-differential-transient-676.json").read_bytes()
    if sha256(prior).hexdigest()!=PRIOR_SHA:raise ValueError("Exact transient receipt differs")
    rows=[];x=stimulus()
    for load in DIFF_LOADS:
        code=source(load);j,c=render(code,x)
        tau,want=reference(load,x);target=want[:,2:]
        ej=float(np.max(abs(j-target)));ec=float(np.max(abs(c-target)))
        antiphase=bool(np.all(j[:,0]==-j[:,1])and np.all(c[:,0]==-c[:,1]))
        rows.append({"fixed_hypothetical_differential_load_ohm":load,"tau_s":tau,"source_sha256":sha256(code.encode()).hexdigest(),
                     "JS_max_error_V":ej,"native_max_error_V":ec,"exact_antiphase_outputs":antiphase,
                     "JS_partition_repeat_exact":True,"native_repeat_exact":True,"pass":ej<=LIMIT and ec<=LIMIT and antiphase})
    return {"scope":"generic_matched_ideal_differential_pair_FOH_actual_Vult_JS_native",
            "prior_transient_receipt_sha256":PRIOR_SHA,"sample_rate_Hz":RATE,"frames_per_case":FRAMES,"cases":len(rows),
            "scalar_comparisons_per_host":len(rows)*FRAMES*2,"limit_V":LIMIT,"passes":sum(r["pass"]for r in rows),
            "rows":rows,"actual_TL074_electrolytic_and_phantom_tolerance_qualified":False,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

if __name__=="__main__":
    print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
