"""Original generic fixed six-state FOH high-pass loop, actual Vult JS/native hosts."""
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
from scripts.check_bmc086_linear_loop_poles import parameters,state_matrix
from scripts.check_bmc086_linear_loop_transient import reference,stimulus,RATE,FRAMES
from scripts.check_bmc086_closed_linear_loop import A,LOAD

PRIOR="b08ea6321d97aba4e90978591cbbaf660c62b5505c4b865758c0b051960240f9"
LIMIT=2e-5
COEFFICIENT_PATH=ROOT/"database/source-revision-audits/ideal-hp-loop-coefficients-789.json"
COEFFICIENT_SHA="de94f0e1f0bb556ad67a23e6126b59453512694e95703036953228ae38373820"


def coefficients(r,f):
    zr,y0,y1,tau,g,t_out,k=parameters(r,f)
    matrix=np.zeros((8,8));matrix[:6,:6]=state_matrix(r,f)
    matrix[0,6]=-A/(470000*y1);matrix[6,7]=1.
    update=expm(matrix/RATE)
    # Express exact FOH forcing directly with the two adjacent sample values.
    current=update[:6,7]*RATE
    previous=update[:6,6]-current
    output=np.zeros((4,6))
    for j,x in enumerate(np.eye(6)):
        v=x[0]
        for z in x[1:5]:v=g*(v-z)
        raw=k*(v-x[5]);wiper=(raw*f*470000-x[0]/A*(zr-470000))/zr
        output[:,j]=[x[0],wiper,raw,raw*LOAD/(1000+LOAD)]
    return update[:6,:6],previous,current,output


def expression(coeff,names):
    return "+".join(f"({c:.17e})*{name}"for c,name in zip(coeff,names))


def source_coefficients(r,f):
    """Replay the archived exact profiles; independent matrix math remains separate."""
    raw=COEFFICIENT_PATH.read_bytes()
    if sha256(raw).hexdigest()!=COEFFICIENT_SHA:
        raise ValueError("Compiled coefficient ledger differs")
    matches=[x for x in json.loads(raw)["profiles"]if x["r_ohm"]==r and x["resonance_fraction"]==f]
    if len(matches)>1:raise ValueError("Duplicate fixed coefficient profile")
    if not matches:
        return coefficients(r,f)
    row=matches[0]
    parts=tuple(np.array(row[k],dtype=float)for k in ("matrix","previous","current","output"))
    if tuple(x.shape for x in parts)!=((6,6),(6,),(6,),(4,6))or not all(np.isfinite(x).all()for x in parts):
        raise ValueError("Fixed coefficient shape or value differs")
    return parts


def source(r,f):
    m,p,c,out=source_coefficients(r,f)
    states=[f"s{i}"for i in range(6)];nn=[f"n{i}"for i in range(6)]
    lines=["// Generic fixed ideal state-space FOH reference, not hardware.",
           "fun route(input:real) {"]
    lines += [f"  mem {s};"for s in states]+["  mem prior;"]
    for i in range(6):
        lines.append(f"  val {nn[i]}="+expression([*m[i],p[i],c[i]],[*states,"prior","input"])+";")
    lines += [f"  {s}={n};"for s,n in zip(states,nn)]+["  prior=input;"]
    lines += [f"  val o{i}="+expression(out[i],nn)+";"for i in range(4)]
    lines += ["  return (o0,o1,o2,o3);","}",
              "fun process(x:real):real { val (a,b,c,d)=route(x); return d; }",
              "fun noteOn(note:int,velocity:int,channel:int) {}",
              "fun noteOff(note:int,channel:int) {}","fun controlChange(control:int,value:int,channel:int) {}"]
    return "\n".join(lines)+"\n"


JS=r"""
const {js,x}=JSON.parse(require('fs').readFileSync(0,'utf8')),api={};new Function(js).call(api);
function run(parts){const c=api.Circuit_route_init(),out=[];let i=0;
 for(const n of parts)for(let j=0;j<n;j++){
  const v=x[i++];if(!Number.isFinite(v)||Math.abs(v)>.11)throw Error('scope');
  api.Circuit_route(c,v);out.push(Array.from({length:4},(_,k)=>api['Circuit_route_ret_'+k](c)));
 }if(i!==x.length)throw Error('partition');return out;}
const a=run([x.length]);if(JSON.stringify(a)!==JSON.stringify(run([1,127,4096,x.length-4224]))||JSON.stringify(a)!==JSON.stringify(run([x.length])))throw Error('repeat');
console.log(JSON.stringify(a));
"""
CPP=r"""
#include <iostream>
#include <iomanip>
#include <cmath>
#include "circuit.h"
int main(){ Circuit_route_type c;Circuit_route_init(c);float v;
 while(std::cin>>v){
 if(!std::isfinite(v)||std::fabs(v)>.11f)return 2;
 Circuit_route(c,v);std::cout<<std::setprecision(9)<<Circuit_route_ret_0(c)<<" "<<Circuit_route_ret_1(c)<<" "<<Circuit_route_ret_2(c)<<" "<<Circuit_route_ret_3(c)<<"\n";}
 return std::cin.eof()?0:2;}
"""


def render(r,f,x):
    if x.ndim!=1 or len(x)<4224 or not np.isfinite(x).all()or np.max(abs(x))>.11 or x[0]!=0:
        raise ValueError("Require bounded 1D zero-start engineering frames")
    compiler=ROOT/"node_modules/.bin/vultc"
    with tempfile.TemporaryDirectory()as td:
        p=Path(td);(p/"Circuit.vult").write_text(source(r,f))
        js=subprocess.check_output([compiler,"-jscode",p/"Circuit.vult"],text=True,timeout=30)
        j=np.asarray(json.loads(subprocess.check_output(["node","-e",JS],input=json.dumps({"js":js,"x":x.tolist()}).encode(),timeout=30)))
        subprocess.run([compiler,"-ccode","-o","circuit","Circuit.vult"],cwd=p,check=True,capture_output=True,timeout=30)
        (p/"host.cpp").write_text(CPP)
        subprocess.run(["c++","-O2","-std=c++17","-ffp-contract=off","-I",str(ROOT/"plugins"),
                        "circuit.cpp","host.cpp","-o","host"],cwd=p,check=True,capture_output=True,timeout=30)
        payload="".join(f"{v:.17g}\n"for v in x).encode()
        raw=subprocess.check_output([p/"host"],input=payload,timeout=30)
        if raw!=subprocess.check_output([p/"host"],input=payload,timeout=30):raise ValueError("Native replay differs")
        bad=subprocess.run([p/"host"],input=b".5\n",capture_output=True,timeout=30)
        if bad.returncode!=2 or bad.stdout:raise ValueError("Out-of-scope native input accepted")
        c=np.asarray([[float(v)for v in line.split()]for line in raw.decode().splitlines()])
    if j.shape!=(len(x),4)or c.shape!=j.shape or not np.isfinite(j).all()or not np.isfinite(c).all():
        raise ValueError("Host output incomplete")
    return j,c


def measure():
    raw=(ROOT/"database/source-revision-audits/bmc086-linear-loop-transient-781.json").read_bytes()
    if sha256(raw).hexdigest()!=PRIOR:raise ValueError("Prior bounded transient differs")
    x=stimulus();rows=[]
    for row in json.loads(raw)["rows"]:
        r,f=row["imposed_incremental_resistance_ohm"],row["resonance_fraction"]
        expected=reference(r,f,x)
        j,c=render(r,f,x)
        ej=float(np.max(abs(j-expected)));ec=float(np.max(abs(c-expected)))
        rows.append({"imposed_incremental_resistance_ohm":r,"resonance_fraction":f,"source_sha256":sha256(source(r,f).encode()).hexdigest(),
                     "js_max_error_v":ej,"native_max_error_v":ec,
                     "js_trace_sha256":sha256(j.astype("<f8").tobytes()).hexdigest(),
                     "native_trace_sha256":sha256(c.astype("<f8").tobytes()).hexdigest(),
                     "pass":ej<=LIMIT and ec<=LIMIT})
    return {"scope":"original_generic_fixed_six_state_HP_loop_FOH_actual_compiled_hosts",
            "prior_transient_sha256":PRIOR,"prior_refused_bias_conditions_retained":50,
            "rate_hz":RATE,"frames_per_case":FRAMES,"scalar_comparisons_per_host":len(rows)*FRAMES*4,"limit_v":LIMIT,
            "rows":rows,"passes":sum(r["pass"]for r in rows),"JS_partition_and_repeat_exact":True,
            "native_repeat_exact":True,"real_time_device_and_plugin_ABI_qualified":False,
            "actual_nonlinear_diode_and_hardware_qualified":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}


if __name__=="__main__":
    print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
