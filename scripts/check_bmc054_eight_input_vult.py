"""Separate author-described eight-input ideal line variant in compiled Vult."""
import json
import subprocess
import sys
import tempfile
from hashlib import sha256
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_bmc054_eight_input_line import reference,alternate,spice,PAIRS,PROBES,LOADS
from scripts.check_bmc054_line_vult import JS as JS4,FRAMES,RATE,JL,CL
from scripts.check_ideal_hp_loop_runtime import expression
JS=JS4.replace("v.length!==4","v.length!==8")
CPP=r"""
#include <iostream>
#include <iomanip>
#include <cmath>
#include "circuit.h"
int main(){Circuit_route_type c;Circuit_route_init(c);float a[8];
 while(std::cin>>a[0]){
  for(int i=1;i<8;i++)if(!(std::cin>>a[i]))return 2;
  for(float v:a)if(!std::isfinite(v)||std::fabs(v)>1)return 2;
  Circuit_route(c,a[0],a[1],a[2],a[3],a[4],a[5],a[6],a[7]);std::cout<<std::setprecision(9)<<Circuit_route_ret_0(c)<<" "<<Circuit_route_ret_1(c)<<"\n";}
 return std::cin.eof()?0:2;}
"""
def stimulus():
    t=np.arange(FRAMES)/RATE
    return np.column_stack([.15*np.sin(2*np.pi*f*t)+.025*np.cos(2*np.pi*(f+311)*t)for f in (173,437,997,3001,127,521,1301,4201)])
def source(pair,loads):
    basis=np.asarray([reference(pair,(v[:4],v[4:]),loads)[-2:]for v in np.eye(8)])
    names=[f"x{i}"for i in range(8)]
    args=",".join(f"{n}:real"for n in names)
    return "\n".join(["// Conditional BMC054 alternate eight-input line variant, not hardware.",
        f"fun route({args}) {{","  val l="+expression(basis[:,0],names)+";","  val r="+expression(basis[:,1],names)+";",
        "  return (l,r);","}","fun process(x:real):real { val (a,b)=route(x,0.0,0.0,0.0,0.0,0.0,0.0,0.0); return a; }",
        "fun noteOn(note:int,velocity:int,channel:int) {}","fun noteOff(note:int,channel:int) {}","fun controlChange(control:int,value:int,channel:int) {}",""])
def render(pair,loads,x):
    if x.ndim!=2 or x.shape[1]!=8 or not np.isfinite(x).all()or np.max(abs(x))>1:raise ValueError("Invalid bounded frames")
    s=source(pair,loads);compiler=ROOT/"node_modules/.bin/vultc"
    with tempfile.TemporaryDirectory()as td:
        p=Path(td);(p/"Circuit.vult").write_text(s)
        js=subprocess.check_output([compiler,"-jscode",p/"Circuit.vult"],text=True,timeout=30)
        j=np.asarray(json.loads(subprocess.check_output(["node","-e",JS],input=json.dumps({"js":js,"x":x.tolist()}).encode(),timeout=30)))
        subprocess.run([compiler,"-ccode","-o","circuit","Circuit.vult"],cwd=p,check=True,capture_output=True,timeout=30)
        (p/"host.cpp").write_text(CPP);subprocess.run(["c++","-O2","-std=c++17","-ffp-contract=off","-I",str(ROOT/"plugins"),"circuit.cpp","host.cpp","-o","host"],cwd=p,check=True,capture_output=True,timeout=30)
        payload="".join(" ".join(f"{v:.17g}"for v in row)+"\n"for row in x).encode()
        raw=subprocess.check_output([p/"host"],input=payload,timeout=30)
        if raw!=subprocess.check_output([p/"host"],input=payload,timeout=30):raise ValueError("Native replay differs")
        bad=subprocess.run([p/"host"],input=b"0 0 0 0 0 0 0 1.5\n",capture_output=True,timeout=30)
        if bad.returncode!=2 or bad.stdout:raise ValueError("Out-of-range native accepted")
        c=np.asarray([[float(v)for v in line.split()]for line in raw.decode().splitlines()])
    if j.shape!=(len(x),2)or c.shape!=j.shape or not np.isfinite(j).all()or not np.isfinite(c).all():raise ValueError("Incomplete output")
    return s,j,c
def measure():
    x=stimulus();rows=[]
    for i,pair in enumerate(PAIRS):
        loads=LOADS[i%len(LOADS)];s,j,c=render(pair,loads,x)
        basis=np.asarray([spice(alternate(pair,(v[:4],v[4:]),loads),PROBES)[-2:]for v in np.eye(8)])
        target=x@basis;ej=float(np.max(abs(j-target)));ec=float(np.max(abs(c-target)))
        rows.append({"profile_pair":pair,"loads_ohm":loads,"spice_basis":basis.tolist(),
                     "source_sha256":sha256(s.encode()).hexdigest(),"js_trace_sha256":sha256(j.astype("<f8").tobytes()).hexdigest(),
                     "native_trace_sha256":sha256(c.astype("<f8").tobytes()).hexdigest(),
                     "js_spice_error_v":ej,"native_spice_error_v":ec,"js_pass":ej<=JL,"native_pass":ec<=CL})
    return {"scope":"BMC054_eight_input_alternate_two_line_compiled_ideal_Vult_SPICE_DC_basis",
            "rows":rows,"js_passes":sum(r["js_pass"]for r in rows),"native_passes":sum(r["native_pass"]for r in rows),
            "frames_per_profile":FRAMES,"rate_hz":RATE,"scalar_comparisons_per_host":len(rows)*FRAMES*2,
            "js_limit_v":JL,"native_limit_v":CL,"actual_8_input_PCB_or_plugin_qualified":False,"whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
