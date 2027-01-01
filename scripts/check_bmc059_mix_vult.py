"""Actual Vult hosts for imposed comparator output words, not comparator dynamics."""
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
from scripts.check_bmc059_mix_states import SCENARIOS,RIN,A,GROUPS
from scripts.check_bmc054_line_vult import JL,CL
from scripts.check_ideal_hp_loop_runtime import expression
REPEATS=16
JS=r"""
const {js,x}=JSON.parse(require('fs').readFileSync(0,'utf8')),api={}; new Function(js).call(api);
function run(parts){const c=api.Circuit_route_init(),out=[];let k=0;
 for(const n of parts)for(let i=0;i<n;i++){
  const v=x[k++];if(v.length!==7||v.some(a=>a!==-1&&a!==1))throw Error('scope');
  api.Circuit_route(c,...v);out.push([api.Circuit_route_ret_0(c),api.Circuit_route_ret_1(c),api.Circuit_route_ret_2(c)]);
 }if(k!==x.length)throw Error('length');return out;}
const a=run([x.length]);if(JSON.stringify(a)!==JSON.stringify(run([1,127,1024,x.length-1152]))||JSON.stringify(a)!==JSON.stringify(run([x.length])))throw Error('repeat');
console.log(JSON.stringify(a));
"""
CPP=r"""
#include <iostream>
#include <iomanip>
#include "circuit.h"
int main(){Circuit_route_type c;Circuit_route_init(c);float a[7];
 while(std::cin>>a[0]){
  for(int i=1;i<7;i++)if(!(std::cin>>a[i]))return 2;
  for(float v:a)if(v!=-1.f&&v!=1.f)return 2;
  Circuit_route(c,a[0],a[1],a[2],a[3],a[4],a[5],a[6]);
  std::cout<<std::setprecision(9)<<Circuit_route_ret_0(c)<<" "<<Circuit_route_ret_1(c)<<" "<<Circuit_route_ret_2(c)<<"\n";}
 return std::cin.eof()?0:2;}
"""
def source(scenario):
    _,rf,low,high,loads=scenario
    if low!=-high:raise ValueError("Only symmetric imposed levels")
    names=[f"x{i}"for i in range(7)];args=",".join(f"{n}:real"for n in names)
    lines=["// BMC059 conditional forced comparator level mix, not an actual comparator model.",f"fun route({args}) {{"]
    for k,(name,load)in enumerate(zip(GROUPS,loads)):
        members=GROUPS[name];r=RIN[name]
        coeff=-A*(rf/r)*high/(A+1+len(members)*rf/r)*load/(load+1000)
        lines.append(f"  val o{k}="+expression([coeff if j in members else 0 for j in range(7)],names)+";")
    return "\n".join(lines+["  return (o0,o1,o2);","}","fun process(x:real):real { val (a,b,c)=route(x,x,x,x,x,x,x); return a; }",
        "fun noteOn(note:int,velocity:int,channel:int) {}","fun noteOff(note:int,channel:int) {}","fun controlChange(control:int,value:int,channel:int) {}",""])
def render(scenario,x):
    s=source(scenario);compiler=ROOT/"node_modules/.bin/vultc"
    with tempfile.TemporaryDirectory()as td:
        p=Path(td);(p/"Circuit.vult").write_text(s)
        js=subprocess.check_output([compiler,"-jscode",p/"Circuit.vult"],text=True,timeout=30)
        j=np.asarray(json.loads(subprocess.check_output(["node","-e",JS],input=json.dumps({"js":js,"x":x.tolist()}).encode(),timeout=30)))
        subprocess.run([compiler,"-ccode","-o","circuit","Circuit.vult"],cwd=p,check=True,capture_output=True,timeout=30)
        (p/"host.cpp").write_text(CPP)
        subprocess.run(["c++","-O2","-std=c++17","-ffp-contract=off","-I",str(ROOT/"plugins"),"circuit.cpp","host.cpp","-o","host"],cwd=p,check=True,capture_output=True,timeout=30)
        payload="".join(" ".join(str(v)for v in row)+"\n"for row in x).encode()
        raw=subprocess.check_output([p/"host"],input=payload,timeout=30)
        if raw!=subprocess.check_output([p/"host"],input=payload,timeout=30):raise ValueError("Native replay differs")
        bad=subprocess.run([p/"host"],input=b"-1 1 -1 1 -1 1 0\n",capture_output=True,timeout=30)
        if bad.returncode!=2 or bad.stdout:raise ValueError("Invalid state accepted")
        c=np.asarray([[float(v)for v in line.split()]for line in raw.decode().splitlines()])
    if j.shape!=(len(x),3)or c.shape!=j.shape or not np.isfinite(j).all()or not np.isfinite(c).all():raise ValueError("Incomplete output")
    return s,j,c
def measure():
    prior=ROOT/"database/source-revision-audits/bmc059-mix-states-952.json"
    raw=prior.read_bytes();r=json.loads(raw)
    if r["passes"]!=256:raise ValueError("Conditional source reference refusal")
    words=list(itertools.product((0,1),repeat=7));x=np.tile(2*np.asarray(words)-1,(REPEATS,1))
    rows=[]
    for scenario in SCENARIOS:
        targets={tuple(q["bits_top_to_bottom"]):q["actual_v"][-3:]for q in r["rows"]if q["nominal_supply_v"]==scenario[0]}
        target=np.tile(np.asarray([targets[w]for w in words]),(REPEATS,1))
        s,j,c=render(scenario,x)
        ej=float(np.max(abs(j-target)));ec=float(np.max(abs(c-target)))
        rows.append({"scenario":scenario,"source_sha256":sha256(s.encode()).hexdigest(),
                     "js_trace_sha256":sha256(j.astype("<f8").tobytes()).hexdigest(),
                     "native_trace_sha256":sha256(c.astype("<f8").tobytes()).hexdigest(),
                     "js_spice_error_v":ej,"native_spice_error_v":ec,"js_pass":ej<=JL,"native_pass":ec<=CL})
    return {"scope":"BMC059_imposed_binary_comparator_levels_compiled_mix_JS_native_vs_SPICE",
            "prior_sha256":sha256(raw).hexdigest(),"rows":rows,"js_passes":sum(q["js_pass"]for q in rows),
            "native_passes":sum(q["native_pass"]for q in rows),"unique_state_words_per_scenario":128,"repeats":REPEATS,
            "scalar_comparisons_per_host":len(rows)*len(x)*3,"js_limit_v":JL,"native_limit_v":CL,
            "actual_comparator_decisions_and_dynamics_qualified":False,"whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
