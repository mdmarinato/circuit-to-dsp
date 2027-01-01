"""Original eight independent matched loaded ideal coupling lanes, actual Vult hosts."""
import json
import math
import subprocess
import sys
import tempfile
from hashlib import sha256
from pathlib import Path
import numpy as np

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_bmc094_coupling_transient import reference,RATE
from scripts.check_bmc094_coupling_boundary import C1,C2

PRIOR="741cbe6db74889a6c262d83b75591ffddce9ef8bc2f3992d5462b978e51c036d"
TRIMS=(50000.,10000.)
FRACTIONS=(0.,.125,.25,.5,.75,1.,.33,.67)
LOAD=2000.
SHUNTS=(100000.,100000.)
RS=1000.
LIMIT=2e-5
FRAMES=8192


def source(trim):
    if trim not in TRIMS:raise ValueError("Unreviewed trim configuration")
    half=1/(2/LOAD+1/SHUNTS[0])
    tau=(100+half)*(C1+C2)
    dt=1/RATE;rise=-math.expm1(-dt/tau)
    a=1-rise;b0=1-tau*rise/dt;b1=rise-b0;k=half/(100+half)
    args=",".join(f"x{i}:real" for i in range(8))
    route="\n".join(f"  val (p{i},n{i})=lane(x{i}*{trim*f/(68000+RS+trim*f):.17e});" for i,f in enumerate(FRACTIONS))
    returns=",".join(f"{leg}{i}" for i in range(8) for leg in ("p","n"))
    return f"""// Generic independent eight-lane matched ideal reference; fixed trim {trim:g}.
fun lane(x:real) {{
  mem lp; mem prev;
  val next={a:.17e}*lp+{b0:.17e}*x+{b1:.17e}*prev;
  lp=next; prev=x;
  val p={k:.17e}*(x-next);
  return (p,0.0-p);
}}
fun route({args}) {{
{route}
  return ({returns});
}}
fun process(x:real):real {{ val (p,n)=lane(x); return p; }}
fun noteOn(note:int,velocity:int,channel:int) {{}}
fun noteOff(note:int,channel:int) {{}}
fun controlChange(control:int,value:int,channel:int) {{}}
"""


def fixtures():
    x=np.zeros((FRAMES,8))
    # Each channel has a distinct timing/frequency and signed step; first half
    # exercises strict isolation, second half simultaneous nonidentical inputs.
    for k in range(8):
        x[1+256*k:1+256*k+128,k]=.04*(-1)**k
    t=np.arange(FRAMES-4096)/RATE
    for k in range(8):
        x[4096:,k]=.04*np.sin(2*np.pi*(137+91*k)*t)+.012*np.cos(2*np.pi*(31+17*k)*t)
    x[0]=0
    return x


JS=r"""
const {js,x}=JSON.parse(require('fs').readFileSync(0,'utf8')),api={};new Function(js).call(api);
function run(parts){const ctx=api.Circuit_route_init(),out=[];let i=0;
 for(const n of parts)for(let j=0;j<n;j++){
  const row=x[i++];if(!Array.isArray(row)||row.length!==8||!row.every(v=>Number.isFinite(v)&&Math.abs(v)<=.1))throw Error('scope');
  api.Circuit_route(ctx,...row);out.push(Array.from({length:16},(_,k)=>api['Circuit_route_ret_'+k](ctx)));
 }if(i!==x.length)throw Error('partition');return out;}
const a=run([x.length]);if(JSON.stringify(a)!==JSON.stringify(run([1,127,4096,x.length-4224]))||JSON.stringify(a)!==JSON.stringify(run([x.length])))throw Error('repeat');
console.log(JSON.stringify(a));
"""
CPP=r"""
#include <iostream>
#include <iomanip>
#include <cmath>
#include "circuit.h"
int main(){ Circuit_route_type c;Circuit_route_init(c);float v[8];
 while(std::cin>>v[0]){for(int k=1;k<8;k++)if(!(std::cin>>v[k]))return 2;
 for(int k=0;k<8;k++)if(!std::isfinite(v[k])||std::fabs(v[k])>.1f)return 2;
 Circuit_route(c,ARGS);
 std::cout<<std::setprecision(9)<<RETURNS<<"\n";}
 return std::cin.eof()?0:2;}
""".replace("ARGS",",".join(f"v[{i}]"for i in range(8))).replace("RETURNS",'<<" "<<'.join(f"Circuit_route_ret_{i}(c)"for i in range(16)))


def render(code,x):
    if x.ndim!=2 or x.shape[1]!=8 or len(x)<4224 or not np.isfinite(x).all() or np.max(abs(x))>.1 or np.any(x[0]!=0):
        raise ValueError("Require bounded eight-lane zero-start frames")
    compiler=ROOT/"node_modules/.bin/vultc"
    with tempfile.TemporaryDirectory()as tmp:
        p=Path(tmp);(p/"Circuit.vult").write_text(code)
        js=subprocess.check_output([compiler,"-jscode",p/"Circuit.vult"],text=True,timeout=30)
        j=np.asarray(json.loads(subprocess.check_output(["node","-e",JS],input=json.dumps({"js":js,"x":x.tolist()}).encode(),timeout=60)))
        subprocess.run([compiler,"-ccode","-o","circuit","Circuit.vult"],cwd=p,check=True,capture_output=True,timeout=30)
        (p/"host.cpp").write_text(CPP)
        subprocess.run(["c++","-O2","-std=c++17","-ffp-contract=off","-I",str(ROOT/"plugins"),
                        "circuit.cpp","host.cpp","-o","host"],cwd=p,check=True,capture_output=True,timeout=30)
        payload="".join(" ".join(f"{v:.17g}"for v in row)+"\n"for row in x).encode()
        raw=subprocess.check_output([p/"host"],input=payload,timeout=30)
        if raw!=subprocess.check_output([p/"host"],input=payload,timeout=30):raise ValueError("Native repeat changed")
        bad=subprocess.run([p/"host"],input=b"0 0 0 0 0 0 0 .11\n",capture_output=True,timeout=30)
        if bad.returncode!=2 or bad.stdout:raise ValueError("Invalid native input escaped")
        c=np.asarray([[float(v)for v in line.split()]for line in raw.decode().splitlines()])
    if j.shape!=(len(x),16)or c.shape!=j.shape or not np.isfinite(j).all()or not np.isfinite(c).all():
        raise ValueError("Incomplete host output")
    return j,c


def measure():
    raw=(ROOT/"database/source-revision-audits/bmc094-coupling-transient-714.json").read_bytes()
    if sha256(raw).hexdigest()!=PRIOR:raise ValueError("Exact transient receipt differs")
    x=fixtures()
    rows=[]
    # Explicit isolated lane-seven stimulus; other states start at zero.
    isolated_x=np.zeros_like(x);isolated_x[:,7]=x[:,7]
    for trim in TRIMS:
        code=source(trim);j,c=render(code,x)
        target=np.column_stack([reference(LOAD,SHUNTS,x[:,k]*trim*f/(68000+RS+trim*f))[1]
                                for k,f in enumerate(FRACTIONS)])
        ej=float(np.max(abs(j-target)));ec=float(np.max(abs(c-target)))
        anti=bool(np.all(j[:,::2]==-j[:,1::2])and np.all(c[:,::2]==-c[:,1::2]))
        ji,ci=render(code,isolated_x)
        isolation=bool(np.all(ji[:,:14]==0)and np.all(ci[:,:14]==0)and np.any(ji[:,14]!=0))
        rows.append({"trim_total_ohm":trim,"source_sha256":sha256(code.encode()).hexdigest(),
                     "JS_max_error_v":ej,"native_max_error_v":ec,"antiphase_exact":anti,
                     "single_lane_isolation_exact":isolation,"JS_repeat_partition_exact":True,
                     "native_repeat_exact":True,"pass":ej<=LIMIT and ec<=LIMIT and anti and isolation})
    return {"scope":"original_generic_eight_independent_lanes_matched_loaded_ideal_FOH",
            "prior_receipt_sha256":PRIOR,"rate_hz":RATE,"frames_per_case":FRAMES,
            "fixed_fractions":FRACTIONS,"hypothetical_source_resistance_ohm":RS,
            "hypothetical_diff_load_ohm":LOAD,"hypothetical_side_loads_ohm":SHUNTS,
            "limit_v":LIMIT,"rows":rows,"passes":sum(r["pass"]for r in rows),
            "scalar_comparisons_per_host":len(rows)*FRAMES*16,
            "actual_eight_channel_package_and_supply_qualified":False,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}


if __name__=="__main__":
    print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
