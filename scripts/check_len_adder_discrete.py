"""Actual Vult JS and native compiled impulse response against source reference.

Mapped and nominal frequency comparisons remain distinct; above the analog
fit coverage or Nyquist, the observation is refused, not extrapolated.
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
from circuit2dsp.len_adder_fit import RATES,joint_source,sections
from scripts.check_len_adder_signal_reference import checked_source,model_bytes,TL072_SHA,TL074_SHA,deck,PROBES
from scripts.check_len_buff_mult_tl074 import translate_linear_poly
from scripts.check_len_adder_fit import LIMITS
from scripts.spice_decks import ac_responses

FREQS=(125,500,1000,5000,10000,20000,30000,40000)
FIT=ROOT/"database/source-revision-audits/len-adder-fit-204.json"
COMPILER=ROOT/"node_modules/.bin/vultc"
N=4096


def render(source,n=N):
    with TemporaryDirectory() as tmp:
        work=Path(tmp);p=work/"Circuit.vult";p.write_text(source)
        js=subprocess.check_output([COMPILER,"-jscode",p],text=True,timeout=30)
        raw=subprocess.check_output(["node","-e",'''
const {source,n}=JSON.parse(require('fs').readFileSync(0,'utf8')),e={};new Function(source).call(e);
function run(){return Array.from({length:6},(_,side)=>{const c=e.Circuit_route_init();return Array.from({length:n},(_,i)=>{
e.Circuit_route(c,...Array.from({length:6},(_,j)=>i===0&&side===j?1:0));return [e.Circuit_route_ret_0(c),e.Circuit_route_ret_1(c)];});});}
const a=run();if(JSON.stringify(a)!==JSON.stringify(run()))throw Error('Reset mismatch');console.log(JSON.stringify(a));
'''],input=json.dumps({"source":js,"n":n}).encode(),timeout=30)
        jsout=np.asarray(json.loads(raw))
        subprocess.run([COMPILER,"-ccode","-o","circuit","Circuit.vult"],cwd=work,check=True,capture_output=True,timeout=30)
        (work/"host.cpp").write_text('''#include <iostream>
#include <iomanip>
#include "circuit.h"
int main(int argc,char** argv){int n=std::stoi(argv[1]);
for(int side=0;side<6;side++){Circuit_route_type c;Circuit_route_init(c);
for(int i=0;i<n;i++){Circuit_route(c,''' + ",".join(f"(i==0&&side=={j})?1.f:0.f" for j in range(6))+''');
std::cout<<std::setprecision(9)<<Circuit_route_ret_0(c)<<" "<<Circuit_route_ret_1(c)<<"\\n";}}}
''')
        subprocess.run([shutil.which("c++"),"-O2","-std=c++17","-ffp-contract=off","-I",str(ROOT/"plugins"),"circuit.cpp","host.cpp","-o","host"],cwd=work,check=True,capture_output=True,timeout=30)
        r=subprocess.check_output([work/"host",str(n)],timeout=30)
        if r!=subprocess.check_output([work/"host",str(n)],timeout=30):raise ValueError("Native reset mismatch.")
        native=np.asarray([[float(v) for v in row.split()] for row in r.decode().splitlines()]).reshape(6,n,2)
    if jsout.shape!=(6,n,2) or not np.isfinite(jsout).all() or not np.isfinite(native).all():
        raise ValueError("Invalid generated output.")
    return jsout,native


def measure(m74,m72):
    fits=json.loads(FIT.read_text())["results"]
    decks={f"{rail}-{driver}":deck(m74,m72,(True,)*6,driver,rail)
           for rail in (12,15) for driver in range(1,7)}
    observations=[]; implementations=[]
    for rate in RATES:
        fs=[f for f in FREQS if f<rate/2]
        mapped=[rate/np.pi*np.tan(np.pi*f/rate) for f in fs]
        refs_freq=sorted(set(fs+[m for m in mapped if m<=40000]))
        refs=ac_responses(decks,refs_freq,probes=PROBES)
        angles=np.exp(-2j*np.pi*np.outer(np.asarray(fs)/rate,np.arange(N)))
        for rail in (12,15):
            population=[r for r in fits if r["rail_v"]==rail and r["denominator_order"]==3]
            js,native=render(joint_source(population,rate))
            implementations.append({"rate":rate,"rail":rail,"JS_native_max_abs_impulse":float(np.max(abs(js-native))),
                "JS_cross_bus":float(max(np.max(abs(js[:3,:,1])),np.max(abs(js[3:,:,0])))),
                "native_cross_bus":float(max(np.max(abs(native[:3,:,1])),np.max(abs(native[3:,:,0]))))})
            for driver,r in enumerate(population,1):
                side=(driver-1)//3; reference=np.asarray(refs[f"{rail}-{driver}"])
                for j,f in enumerate(fs):
                    z=np.exp(-2j*np.pi*f/rate)
                    theory=1.
                    for b,a in sections(r["fit"],rate):
                        theory*=np.polynomial.polynomial.polyval(z,b)/np.polynomial.polynomial.polyval(z,a)
                    vjs=angles[j]@js[driver-1,:,side];vn=angles[j]@native[driver-1,:,side]
                    row={"rate":rate,"rail":rail,"driver":driver,"nominal_hz":f,"mapped_hz":float(mapped[j]),
                        "JS_formula_abs_error":float(abs(vjs-theory)),"native_formula_abs_error":float(abs(vn-theory))}
                    for label,fref in (("nominal",f),("mapped",mapped[j])):
                        if fref>40000:row[label]={"status":"outside_fit_coverage"};continue
                        target=reference[refs_freq.index(fref),side]
                        errors=[]
                        for v in (vjs,vn):
                            ratio=v/target
                            errors.append([float(abs(20*np.log10(abs(ratio)))),float(abs(np.angle(ratio,deg=True)))])
                        row[label]={"JS":errors[0],"native":errors[1],"JS_pass":all(a<=b for a,b in zip(errors[0],LIMITS)),
                            "native_pass":all(a<=b for a,b in zip(errors[1],LIMITS))}
                    observations.append(row)
    return {"scope":"six_input_two_output_fitted_translated_vendor_discrete_diagnostic",
            "limits_db_deg":LIMITS,"frequencies_hz":FREQS,"impulse_samples":N,"rates":RATES,
            "observations":observations,"implementation":implementations,
            "nyquist_refusals":[{"rate":rate,"frequency_hz":f} for rate in RATES for f in FREQS if f>=rate/2],
            "whole_circuit_DSP_qualified":False,"original_vendor_model_qualified":False,"physical_fidelity":"not_run"}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    p.add_argument("--tl074",type=Path,required=True);p.add_argument("--tl072",type=Path,required=True)
    a=p.parse_args();checked_source(a.directory)
    m74=translate_linear_poly(model_bytes(a.tl074,TL074_SHA));m72=translate_linear_poly(model_bytes(a.tl072,TL072_SHA))
    print(json.dumps(measure(m74,m72),indent=2,allow_nan=False))
