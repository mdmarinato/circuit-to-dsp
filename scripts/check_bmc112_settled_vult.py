"""Compiled ideal event-level count addresses, not analog CMOS or timing."""
import json
import subprocess
import sys
import tempfile
from hashlib import sha256
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
PRIOR_SHA="97be189837a025223339e27516fa597e974ee89c42e259ee5a292827fd2156c1"
SOURCE="""// BMC112 conditional settled count; no physical ripple timing.
fun route(clock:real,reset:real) {
  mem count;
  mem prior;
  if (reset>0.0) { count=0.0; }
  else { if (prior>0.0 && clock==0.0) { count=count+1.0; } }
  if (count>=128.0) { count=0.0; }
  prior=clock;
  val a=count;
  while (a>=8.0) { a=a-8.0; }
  val b=0.0;
  val v=count;
  while (v>=2.0) { v=v-2.0; b=b+1.0; }
  while (b>=8.0) { b=b-8.0; }
  val c=0.0;
  val w=count;
  while (w>=4.0) { w=w-4.0; c=c+1.0; }
  while (c>=8.0) { c=c-8.0; }
  val d=0.0;
  val z=count;
  while (z>=8.0) { z=z-8.0; d=d+1.0; }
  while (d>=8.0) { d=d-8.0; }
  return (a,b,c,d);
}
fun process(x:real):real { val (a,b,c,d)=route(x,0.0); return a; }
fun noteOn(note:int,velocity:int,channel:int) {}
fun noteOff(note:int,channel:int) {}
fun controlChange(control:int,value:int,channel:int) {}
"""
JS=r"""
const {js,x}=JSON.parse(require('fs').readFileSync(0,'utf8')),api={};new Function(js).call(api);
function run(parts){const c=api.Circuit_route_init(),out=[];let j=0;
for(const n of parts)for(let i=0;i<n;i++){const v=x[j++];if(v.length!==2||v.some(k=>k!==0&&k!==1))throw Error('scope');
api.Circuit_route(c,...v);out.push(Array.from({length:4},(_,k)=>api['Circuit_route_ret_'+k](c)));}
if(j!==x.length)throw Error('length');return out;}
const a=run([x.length]);if(JSON.stringify(a)!==JSON.stringify(run([1,31,x.length-32]))||JSON.stringify(a)!==JSON.stringify(run([x.length])))throw Error('repeat');
console.log(JSON.stringify(a));
"""
CPP=r"""
#include <iostream>
#include "circuit.h"
int main(){Circuit_route_type c;Circuit_route_init(c);float a,b;
while(std::cin>>a){if(!(std::cin>>b))return 2;
if((a!=0.f&&a!=1.f)||(b!=0.f&&b!=1.f))return 2;
Circuit_route(c,a,b);
std::cout<<Circuit_route_ret_0(c)<<" "<<Circuit_route_ret_1(c)<<" "<<Circuit_route_ret_2(c)<<" "<<Circuit_route_ret_3(c)<<"\n";}
return std::cin.eof()?0:2;}
"""
def measure():
    raw=(ROOT/"database/source-revision-audits/bmc112-settled-counter-1034.json").read_bytes()
    if sha256(raw).hexdigest()!=PRIOR_SHA:raise ValueError("Earlier counter evidence differs")
    rows=[];r=json.loads(raw)
    compiler=ROOT/"node_modules/.bin/vultc"
    with tempfile.TemporaryDirectory()as td:
        p=Path(td);(p/"Circuit.vult").write_text(SOURCE)
        js=subprocess.check_output([compiler,"-jscode",p/"Circuit.vult"],text=True,timeout=30)
        subprocess.run([compiler,"-ccode","-o","circuit","Circuit.vult"],cwd=p,check=True,capture_output=True,timeout=30)
        (p/"host.cpp").write_text(CPP)
        subprocess.run(["c++","-O2","-std=c++17","-ffp-contract=off","-I",str(ROOT/"plugins"),"circuit.cpp","host.cpp","-o","host"],cwd=p,check=True,capture_output=True,timeout=30)
        for name,events in r["rows"].items():
            x=[[q["clock_cmos"],q["reset_cmos"]]for q in events];want=np.asarray([q["expected"]for q in events])
            j=np.asarray(json.loads(subprocess.check_output(["node","-e",JS],input=json.dumps({"js":js,"x":x}).encode(),timeout=30)))
            payload="".join(f"{a} {b}\n"for a,b in x).encode();craw=subprocess.check_output([p/"host"],input=payload,timeout=30)
            if craw!=subprocess.check_output([p/"host"],input=payload,timeout=30):raise ValueError("Native replay differs")
            c=np.asarray([[float(x)for x in line.split()]for line in craw.decode().splitlines()])
            rows.append({"sequence":name,"frames":len(x),"js_exact":bool(np.array_equal(j,want)),"native_exact":bool(np.array_equal(c,want)),
                "js_trace_sha256":sha256(j.astype("<f8").tobytes()).hexdigest(),"native_trace_sha256":sha256(c.astype("<f8").tobytes()).hexdigest()})
        bad=subprocess.run([p/"host"],input=b".5 0\n",capture_output=True,timeout=30)
        if bad.returncode!=2 or bad.stdout:raise ValueError("Unqualified CMOS level accepted")
    return {"scope":"BMC112_compiled_settled_binary_event_addresses_no_analog_clock",
        "source_sha256":sha256(SOURCE.encode()).hexdigest(),"prior_sha256":PRIOR_SHA,"rows":rows,
        "scalar_comparisons_per_host":sum(q["frames"]*4 for q in rows),
        "actual_cmos_propagation_and_physical_timing_qualified":False,"whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
