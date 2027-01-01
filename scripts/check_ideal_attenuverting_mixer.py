"""Actual compiled Vult JS/native generic ten-argument route; independent loaded DC oracle."""
import json,random,subprocess,sys,tempfile
from hashlib import sha256
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from circuit2dsp.ideal_attenuverting_mixer import PROFILE_ID,VULT_SOURCE,validate_frame
from scripts.check_bmc049_mixer_dc import reference,FRACTIONS

PRIOR="c4312ff3ce0eff3813bb0ccab958065881dfcc2a4bcbe0104517139c2e7391fa"
TOL=2e-6

def fixtures():
    rows=[[*(.1 if i==j else 0. for i in range(5)),*f] for f in FRACTIONS for j in range(5)]
    rng=random.Random(695)
    rows += [[*(rng.uniform(-.1,.1) for _ in range(5)),*(rng.random() for _ in range(5))] for _ in range(1024)]
    return [validate_frame(row) for row in rows]

JS=r"""
const {js,x}=JSON.parse(require('fs').readFileSync(0,'utf8')),api={};new Function(js).call(api);
function run(parts){const c=api.Circuit_route_init(),out=[];let i=0;
 for(const n of parts)for(let j=0;j<n;j++){
  const f=x[i++];if(!Array.isArray(f)||f.length!==10||!f.every(Number.isFinite)||f.slice(0,5).some(v=>Math.abs(v)>.1)||f.slice(5).some(v=>v<0||v>1))throw Error('scope');
  api.Circuit_route(c,...f);out.push(Array.from({length:6},(_,k)=>api['Circuit_route_ret_'+k](c)));
 }if(i!==x.length)throw Error('partition');return out;}
const a=run([x.length]);if(JSON.stringify(a)!==JSON.stringify(run([1,127,x.length-128]))||JSON.stringify(a)!==JSON.stringify(run([x.length])))throw Error('repeat');
console.log(JSON.stringify(a));
"""
CPP=r"""
#include <iostream>
#include <iomanip>
#include <cmath>
#include "circuit.h"
int main(){
 Circuit_route_type c;Circuit_route_init(c);float v[10];
 while(std::cin>>v[0]){
  for(int k=1;k<10;k++)if(!(std::cin>>v[k]))return 2;
  for(int k=0;k<10;k++)if(!std::isfinite(v[k])||(k<5?std::fabs(v[k])>.1f:v[k]<0||v[k]>1))return 2;
  Circuit_route(c,v[0],v[1],v[2],v[3],v[4],v[5],v[6],v[7],v[8],v[9]);
  std::cout<<std::setprecision(9)<<Circuit_route_ret_0(c)<<" "<<Circuit_route_ret_1(c)<<" "<<Circuit_route_ret_2(c)<<" "<<Circuit_route_ret_3(c)<<" "<<Circuit_route_ret_4(c)<<" "<<Circuit_route_ret_5(c)<<"\n";
 }return std::cin.eof()?0:2;
}
"""

def render(frames):
    x=[validate_frame(row) for row in frames]
    compiler=ROOT/"node_modules/.bin/vultc"
    with tempfile.TemporaryDirectory() as tmp:
        p=Path(tmp);(p/"Circuit.vult").write_text(VULT_SOURCE)
        js=subprocess.check_output([compiler,"-jscode",p/"Circuit.vult"],text=True,timeout=30)
        j=np.asarray(json.loads(subprocess.check_output(["node","-e",JS],input=json.dumps({"js":js,"x":x}).encode(),timeout=30)))
        subprocess.run([compiler,"-ccode","-o","circuit","Circuit.vult"],cwd=p,check=True,capture_output=True,timeout=30)
        (p/"host.cpp").write_text(CPP)
        subprocess.run(["c++","-O2","-std=c++17","-ffp-contract=off","-I",str(ROOT/"plugins"),"circuit.cpp","host.cpp","-o","host"],
                       cwd=p,check=True,capture_output=True,timeout=30)
        payload="".join(" ".join(f"{v:.17g}" for v in row)+"\n" for row in x).encode()
        raw=subprocess.check_output([p/"host"],input=payload,timeout=30)
        if raw!=subprocess.check_output([p/"host"],input=payload,timeout=30):raise ValueError("Native repeat differs")
        bad=subprocess.run([p/"host"],input=b"0 0 0 0 0 0 0 0 0 1.1\n",capture_output=True,timeout=30)
        if bad.returncode!=2 or bad.stdout:raise ValueError("Native invalid input escaped")
        c=np.asarray([[float(v) for v in line.split()] for line in raw.decode().splitlines()])
    if j.shape!=(len(x),6) or c.shape!=j.shape or not np.isfinite(j).all() or not np.isfinite(c).all():
        raise ValueError("Incomplete host output")
    return j,c

def measure():
    if sha256((ROOT/"database/source-revision-audits/bmc049-mixer-dc-691.json").read_bytes()).hexdigest()!=PRIOR:
        raise ValueError("Exact visible ideal reference differs")
    x=fixtures()
    target=[]
    for row in x:
        want=reference(row[5:],1000.,100000.,row[:5]);target.append(want[:5]+want[-1:])
    target=np.asarray(target);j,c=render(x)
    ej=float(np.max(abs(j-target)));ec=float(np.max(abs(c-target)))
    basis=len(FRACTIONS)*5
    isolated=all(j[i,k]==0 and c[i,k]==0 for i in range(basis) for k in range(5) if k!=i%5)
    return {"scope":"original_generic_five_input_five_control_six_observation_ideal_static_vult",
            "profile_id":PROFILE_ID,"source_sha256":sha256(VULT_SOURCE.encode()).hexdigest(),"prior_receipt_sha256":PRIOR,
            "frames":len(x),"scalar_comparisons_per_host":int(target.size),"limit_V":TOL,
            "JS_max_error_V":ej,"native_max_error_V":ec,"basis_isolation_exact":isolated,
            "JS_repeat_partition_exact":True,"native_repeat_exact":True,"pass":ej<=TOL and ec<=TOL and isolated,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

if __name__=="__main__":print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
