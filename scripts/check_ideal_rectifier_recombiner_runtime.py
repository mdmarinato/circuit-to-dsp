"""Original generic ideal AC-input and sign-recombination route, actual Vult hosts."""
import json
import math
import subprocess
import sys
import tempfile
from hashlib import sha256
from pathlib import Path
import numpy as np

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_bmc097_recombiner_ideal import reference

PRIOR="1fdbab6079452a9a592a2552beb41d48ef4c85ac49618c5344fe772e7f432fde"
RATE=48000
FRAMES=8192
LOAD=100000.
RS=1000.
TAU=(100000+RS)*.1e-6
GAIN=100000/(100000+RS)
LIMIT=5e-6


def source():
    dt=1/RATE;rise=-math.expm1(-dt/TAU)
    a=1-rise;b0=1-TAU*rise/dt;b1=rise-b0
    kp=LOAD/(LOAD+1000);rn=1/(1/LOAD+1/100000);kn=rn/(rn+1000)
    return f"""// Generic mathematical half-wave routing; fixed loads, 48 kHz.
fun positive(x:real):real {{ if(x>0.0){{return x;}}else{{return 0.0;}} }}
fun negative(x:real):real {{ if(x<0.0){{return x;}}else{{return 0.0;}} }}
fun route(dc1:real,dc2:real,ac:real,ex1:real,ex2:real,mp:real,mn:real) {{
  mem lp; mem prev;
  val next={a:.17e}*lp+{b0:.17e}*ac+{b1:.17e}*prev;
  lp=next; prev=ac;
  val total={GAIN:.17e}*(dc1+dc2+ac-next);
  val jp=(if(mp>0.5) then {kp:.17e} else {kn:.17e})*positive(total);
  val jn=(if(mn>0.5) then {kp:.17e} else {kn:.17e})*negative(total);
  val rp=if(mp>0.5) then ex1*{GAIN:.17e} else jp;
  val rn=if(mn>0.5) then ex2*{GAIN:.17e} else jn;
  val hp=0.0-positive(rp);
  val hn=0.0-negative(rn);
  val mix=0.0-(hp+hn);
  return (total,jp,jn,rp,rn,hp,hn,mix,mix*{kp:.17e});
}}
fun process(x:real):real {{ val (a,b,c,d,e,f,g,h,i)=route(0.0,0.0,x,0.0,0.0,0.0,0.0);return i; }}
fun noteOn(note:int,velocity:int,channel:int) {{}}
fun noteOff(note:int,channel:int) {{}}
fun controlChange(control:int,value:int,channel:int) {{}}
"""


def fixtures():
    t=np.arange(FRAMES)/RATE
    x=np.column_stack([.025*np.sin(2*np.pi*47*t),
                       .019*np.cos(2*np.pi*73*t),.04*np.sin(2*np.pi*383*t),
                       .03*np.sin(2*np.pi*151*t),.037*np.cos(2*np.pi*193*t),
                       (np.arange(FRAMES)//2048)%2, (np.arange(FRAMES)//4096)%2])
    x[0]=0
    return x


def oracle(x):
    dt=1/RATE;rise=-math.expm1(-dt/TAU)
    decay=1-rise;lp=0.;rows=[]
    for i,frame in enumerate(x):
        if i:
            old=x[i-1,2];slope=(frame[2]-old)/dt
            lp=decay*lp+rise*old+slope*(dt-TAU*rise)
        total=GAIN*(frame[0]+frame[1]+frame[2]-lp)
        rows.append([total]+reference(total,tuple(bool(v)for v in frame[5:]),frame[3:5],LOAD))
    return np.asarray(rows)

JS=r"""
const {js,x}=JSON.parse(require('fs').readFileSync(0,'utf8')),api={};new Function(js).call(api);
function run(parts){const c=api.Circuit_route_init(),out=[];let i=0;
 for(const n of parts)for(let j=0;j<n;j++){
  const f=x[i++];if(!Array.isArray(f)||f.length!==7||!f.every(Number.isFinite)||f.slice(0,5).some(v=>Math.abs(v)>.1)||f.slice(5).some(v=>v!==0&&v!==1))throw Error('scope');
  api.Circuit_route(c,...f);out.push(Array.from({length:9},(_,k)=>api['Circuit_route_ret_'+k](c)));
 }if(i!==x.length)throw Error('partition');return out;}
const a=run([x.length]);if(JSON.stringify(a)!==JSON.stringify(run([1,127,4096,x.length-4224]))||JSON.stringify(a)!==JSON.stringify(run([x.length])))throw Error('repeat');
console.log(JSON.stringify(a));
"""
CPP=r"""
#include <iostream>
#include <iomanip>
#include <cmath>
#include "circuit.h"
int main(){ Circuit_route_type c;Circuit_route_init(c);float v[7];
 while(std::cin>>v[0]){for(int k=1;k<7;k++)if(!(std::cin>>v[k]))return 2;
 for(int k=0;k<7;k++)if(!std::isfinite(v[k])||(k<5?std::fabs(v[k])>.1f:(v[k]!=0&&v[k]!=1)))return 2;
 Circuit_route(c,ARGS);std::cout<<std::setprecision(9)<<RETURNS<<"\n";}
 return std::cin.eof()?0:2;}
""".replace("ARGS",",".join(f"v[{i}]"for i in range(7))).replace("RETURNS",'<<" "<<'.join(f"Circuit_route_ret_{i}(c)"for i in range(9)))


def render(x):
    if x.ndim!=2 or x.shape[1]!=7 or len(x)<4224 or not np.isfinite(x).all() or np.max(abs(x[:,:5]))>.1 or not np.isin(x[:,5:],(0,1)).all() or np.any(x[0]!=0):
        raise ValueError("Require exact frame shape, range, mask and zero start")
    compiler=ROOT/"node_modules/.bin/vultc"
    with tempfile.TemporaryDirectory()as tmp:
        p=Path(tmp);(p/"Circuit.vult").write_text(source())
        js=subprocess.check_output([compiler,"-jscode",p/"Circuit.vult"],text=True,timeout=30)
        j=np.asarray(json.loads(subprocess.check_output(["node","-e",JS],input=json.dumps({"js":js,"x":x.tolist()}).encode(),timeout=30)))
        subprocess.run([compiler,"-ccode","-o","circuit","Circuit.vult"],cwd=p,check=True,capture_output=True,timeout=30)
        (p/"host.cpp").write_text(CPP)
        subprocess.run(["c++","-O2","-std=c++17","-ffp-contract=off","-I",str(ROOT/"plugins"),
                        "circuit.cpp","host.cpp","-o","host"],cwd=p,check=True,capture_output=True,timeout=30)
        payload="".join(" ".join(f"{v:.17g}"for v in row)+"\n"for row in x).encode()
        raw=subprocess.check_output([p/"host"],input=payload,timeout=30)
        if raw!=subprocess.check_output([p/"host"],input=payload,timeout=30):raise ValueError("Native repeat changed")
        bad=subprocess.run([p/"host"],input=b"0 0 0 0 0 .5 0\n",capture_output=True,timeout=30)
        if bad.returncode!=2 or bad.stdout:raise ValueError("Invalid masks escaped")
        c=np.asarray([[float(v)for v in line.split()]for line in raw.decode().splitlines()])
    if j.shape!=(len(x),9)or c.shape!=j.shape or not np.isfinite(j).all()or not np.isfinite(c).all():raise ValueError("Host outputs incomplete")
    return j,c


def measure():
    if sha256((ROOT/"database/source-revision-audits/bmc097-recombiner-ideal-726.json").read_bytes()).hexdigest()!=PRIOR:
        raise ValueError("Exact routing receipt differs")
    x=fixtures();want=oracle(x);j,c=render(x)
    err_j=float(np.max(abs(j-want)));err_c=float(np.max(abs(c-want)))
    ideal_polarity=bool(np.all(j[:,1]>=0)and np.all(j[:,2]<=0)and np.all(c[:,1]>=0)and np.all(c[:,2]<=0)
                        and np.all(j[:,5]<=0)and np.all(j[:,6]>=0)and np.all(c[:,5]<=0)and np.all(c[:,6]>=0))
    return {"scope":"original_generic_ideal_FOH_AC_and_conditional_rectifier_routing",
            "prior_receipt_sha256":PRIOR,"source_sha256":sha256(source().encode()).hexdigest(),
            "rate_hz":RATE,"frames":len(x),"scalar_comparisons_per_host":int(want.size),
            "limit_v":LIMIT,"JS_max_error_v":err_j,"native_max_error_v":err_c,
            "ideal_sign_routing":ideal_polarity,"JS_repeat_partition_exact":True,"native_repeat_exact":True,
            "all_four_patch_masks":len(set(map(tuple,x[:,5:])))==4,
            "pass":err_j<=LIMIT and err_c<=LIMIT and ideal_polarity,
            "actual_diode_switching_and_hardware_qualified":False,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}


if __name__=="__main__":
    print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
