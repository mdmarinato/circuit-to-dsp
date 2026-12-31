"""Measure actual Vult JS/C++ joint impulse against translated vendor AC reference.

Rates and thresholds are fixed. Nominal and bilinear-mapped frequency verdicts
are separate; mapped analog frequencies above the previous fit's 40 kHz
holdout coverage are explicitly refused rather than extrapolated.
"""
import argparse
import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from circuit2dsp.len_buff_mult_fit import RATES,coefficients,joint_source
from scripts.check_len_buff_mult_tl074 import verified_inputs,translate_linear_poly,deck,PROBES
from scripts.spice_decks import ac_responses

FIT=ROOT/"database/source-revision-audits/len-buff-mult-fit-192.json"
FREQS=(125,500,2000,5000,10000,15000,20000,30000,40000)
LIMITS=(.001,.05)
N=8192
COMPILER=ROOT/"node_modules/.bin/vultc"


def render(source,n=N):
    with TemporaryDirectory() as tmp:
        work=Path(tmp);p=work/"Circuit.vult";p.write_text(source)
        js=subprocess.check_output([COMPILER,"-jscode",p],text=True,timeout=30)
        if "this.Circuit_route = function" not in js:raise ValueError("No generated joint callback.")
        raw=subprocess.check_output(["node","-e",'''
const {source,n}=JSON.parse(require('fs').readFileSync(0,'utf8')),e={};new Function(source).call(e);
function run(){return [0,1].map(side=>{const c=e.Circuit_route_init();return Array.from({length:n},(_,i)=>{
 e.Circuit_route(c,i===0&&side===0?1:0,i===0&&side===1?1:0);
 return Array.from({length:6},(_,j)=>e['Circuit_route_ret_'+j](c));});});}
const a=run();if(JSON.stringify(a)!==JSON.stringify(run()))throw Error('Reset mismatch');console.log(JSON.stringify(a));
'''],input=json.dumps({"source":js,"n":n}).encode(),timeout=20)
        jsout=np.asarray(json.loads(raw))
        subprocess.run([COMPILER,"-ccode","-o","circuit","Circuit.vult"],cwd=work,check=True,capture_output=True,timeout=30)
        (work/"host.cpp").write_text('''#include <iostream>
#include <iomanip>
#include "circuit.h"
int main(int argc,char** argv){int n=std::stoi(argv[1]);
for(int side=0;side<2;side++){Circuit_route_type c;Circuit_route_init(c);
for(int i=0;i<n;i++){Circuit_route(c,i==0&&side==0?1.f:0.f,i==0&&side==1?1.f:0.f);
std::cout<<std::setprecision(9) << ''' + ' << " " << '.join(f'Circuit_route_ret_{i}(c)' for i in range(6))+''' << "\\n";}}}
''')
        subprocess.run([shutil.which("c++"),"-O2","-std=c++17","-ffp-contract=off","-I",str(ROOT/"plugins"),"circuit.cpp","host.cpp","-o","host"],cwd=work,check=True,capture_output=True,timeout=30)
        r=subprocess.check_output([work/"host",str(n)],timeout=15)
        if r!=subprocess.check_output([work/"host",str(n)],timeout=15):raise ValueError("Native reset mismatch.")
        native=np.asarray([[float(v) for v in row.split()] for row in r.decode().splitlines()]).reshape(2,n,6)
    if jsout.shape!=(2,n,6) or not np.isfinite(jsout).all() or not np.isfinite(native).all():
        raise ValueError("Invalid generated output.")
    return jsout,native


def errors(got,target):
    e=got/target
    return float(abs(20*np.log10(abs(e)))),float(abs(np.angle(e,deg=True)))


def measure(model):
    fits=json.loads(FIT.read_text())["fits"]
    rows=[]; implementation=[]
    for rate in RATES:
        fs=[f for f in FREQS if f<rate/2]
        mapped=[rate/np.pi*np.tan(np.pi*f/rate) for f in fs]
        qualified_mapped=[v for v in mapped if v<=40000]
        ref_freq=sorted(set(fs+qualified_mapped))
        decks={f"{rail}-{side}":deck(model,(True,True),side,rail) for rail in (12,15) for side in (0,1)}
        refs=ac_responses(decks,ref_freq,probes=PROBES)
        angles=np.exp(-2j*np.pi*np.outer(np.asarray(fs)/rate,np.arange(N)))
        for rail in (12,15):
            population=[r for r in fits if r["rail_v"]==rail]
            js,native=render(joint_source(population,rate))
            impl={"rate":rate,"rail":rail,"JS_native_max_abs_impulse":float(np.max(np.abs(js-native))),
                  "JS_cross_bus":float(max(np.max(abs(js[0,:,3:])),np.max(abs(js[1,:,:3])))),
                  "native_cross_bus":float(max(np.max(abs(native[0,:,3:])),np.max(abs(native[1,:,:3]))))}
            implementation.append(impl)
            for i,fit in enumerate(population):
                side=i//3; src=np.asarray(refs[f"{rail}-{side}"])
                a,p=coefficients(fit["gain"],fit["pole_hz"],rate)
                for j,f in enumerate(fs):
                    z=np.exp(-2j*np.pi*f/rate)
                    theory=a*(1+z)/(1-p*z)
                    jsval=angles[j]@js[side,:,i]; natval=angles[j]@native[side,:,i]
                    row={"rate":rate,"rail":rail,"output":i+1,"nominal_hz":f,"mapped_hz":float(mapped[j]),
                         "JS_formula_abs_error":float(abs(jsval-theory)),
                         "native_formula_abs_error":float(abs(natval-theory))}
                    for label,fref in (("nominal",f),("mapped",mapped[j])):
                        if fref>40000:
                            row[label]={"status":"outside_fit_holdout_range"};continue
                        x=src[ref_freq.index(fref)]
                        h=x[i+2]/x[side]
                        ejs=errors(jsval,h); en=errors(natval,h)
                        row[label]={"JS":list(ejs),"native":list(en),
                                    "JS_pass":all(v<=limit for v,limit in zip(ejs,LIMITS)),
                                    "native_pass":all(v<=limit for v,limit in zip(en,LIMITS))}
                    rows.append(row)
    return {"scope":"fitted_translated_macro_discrete_diagnostic_only",
            "limits_db_deg":LIMITS,"impulse_samples":N,"observations":rows,"implementation":implementation,
            "original_vendor_model_qualified":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--schematic",type=Path,required=True);p.add_argument("--model",type=Path,required=True)
    a=p.parse_args();_,model=verified_inputs(a.schematic,a.model)
    print(json.dumps(measure(translate_linear_poly(model)),indent=2,allow_nan=False))
