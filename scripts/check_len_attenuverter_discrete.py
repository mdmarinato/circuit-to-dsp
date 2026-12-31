"""Actual Vult JS/native dual Attenuverter finite signal-fit diagnostic.

Explicit fixed normal states and AC input deviations only. The 1/2 analog
basis is bilinear-mapped as individual stable biquads. Preserve non-minimum
phase zeros; nominal and mapped frequency comparisons are separate. No
reference/offset DC implementation or whole-device qualification.
"""
import argparse
import itertools
import json
import math
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_len_attenuverter_ideal_signal import source_review,audit,FRACTIONS
from scripts.check_len_attenuverter_vendor_signal import vendor_deck
from scripts.check_len_attenuverter_signal_fit import SCALE_HZ,LIMITS
from scripts.check_len_attenuverter_mask_holdout import qualified_fits
from scripts.check_len_adder_signal_reference import model_bytes,TL074_SHA
from scripts.check_len_buff_mult_tl074 import translate_linear_poly
from scripts.spice_decks import ac_responses

RATES=(48000,96000,192000,384000)
FREQS=(125,500,1000,5000,10000,20000,30000,40000)
IDLE_LIMIT=1e-8
N=8192
COMPILER=ROOT/"node_modules/.bin/vultc"
# Circuit-independent band minimax scale from CP242; only 48 kHz host at 8x.
MINIMAX_20K_SCALE=0.9932857389370564


def coefficients(fit,rate,*,mapping="ordinary"):
    if mapping not in ("ordinary","minimax_20k_8x") or (mapping=="minimax_20k_8x" and rate!=384000):
        raise ValueError("Unreviewed mapping/rate.")
    if rate not in RATES or fit.get("status")!="fit":raise ValueError("Require stable fixed-rate fit.")
    b=np.asarray(fit["numerator"],dtype=float);a=np.asarray(fit["denominator"],dtype=float)
    if (b.shape!=(2,) or a.shape!=(3,) or a[0]!=1 or not np.isfinite(b).all()
            or not np.isfinite(a).all() or b[0]==0 or a[-1]==0
            or np.any(np.polynomial.polynomial.polyroots(a).real>=0)):
        raise ValueError("Unqualified analog signal fit.")
    k=rate/(math.pi*SCALE_HZ)
    if mapping=="minimax_20k_8x":k*=MINIMAX_20K_SCALE
    plus=np.array([1.,2.,1.]);mixed=np.array([1.,0.,-1.]);minus=np.array([1.,-2.,1.])
    bd=b[0]*plus+b[1]*k*mixed
    ad=a[0]*plus+a[1]*k*mixed+a[2]*k*k*minus
    if not np.isfinite(bd).all() or not np.isfinite(ad).all() or ad[0]==0:
        raise ValueError("Nonfinite discrete mapping.")
    bd=bd/ad[0];ad=ad/ad[0]
    poles=np.roots(ad)
    if np.any(abs(poles)>=1):raise ValueError("Unstable mapped denominator.")
    return bd,ad


def joint_source(fits,rail,mask,fractions,rate,*,mapping="ordinary"):
    if rail not in (12,15) or len(mask)!=3 or any(type(v) is not bool for v in mask) or tuple(fractions) not in FRACTIONS:
        raise ValueError("Require exact qualified rail, mask and gain boundary.")
    j1,j3,j2=mask;keys=((1,1),(2,2)) if j2 else ((1,1),(2,2),(1,2))
    lines=["// Experimental finite signal approximation; AC deviations only.",
           "fun route(x1:real,x2:real) {"]
    for i in range(len(keys)):lines += [f"  mem d{i}a;",f"  mem d{i}b;"]
    lines += [f"  val u1 = {'x1' if j1 else '0.0'};",f"  val u2 = {'x2' if j3 else 'u1'};"]
    for i,(src,dest) in enumerate(keys):
        fit=fits[(rail,tuple(fractions),j2,src,dest)]
        b,a=coefficients(fit,rate,mapping=mapping)
        lines += [f"  val y{i} = {b[0]:.17e} * u{src} + d{i}a;",
                  f"  d{i}a = {b[1]:.17e} * u{src} - {a[1]:.17e} * y{i} + d{i}b;",
                  f"  d{i}b = {b[2]:.17e} * u{src} - {a[2]:.17e} * y{i};"]
    lines += [f"  return (y0, {'y1' if j2 else 'y1 + y2'});","}",
              "fun process(x:real):real { val (a,b)=route(x,0.0); return a; }",
              "fun noteOn(note:int, velocity:int, channel:int) {}","fun noteOff(note:int, channel:int) {}",
              "fun controlChange(control:int, value:int, channel:int) {}"]
    return "\n".join(lines)+"\n"


def render(source,n=N):
    with TemporaryDirectory() as tmp:
        p=Path(tmp);(p/"Circuit.vult").write_text(source)
        js=subprocess.check_output([COMPILER,"-jscode",p/"Circuit.vult"],text=True,timeout=30)
        raw=subprocess.check_output(["node","-e",'''
const {source,n}=JSON.parse(require('fs').readFileSync(0,'utf8')),e={};new Function(source).call(e);
function run(){return [0,1].map(j=>{const c=e.Circuit_route_init();return Array.from({length:n},(_,i)=>{
e.Circuit_route(c,i===0&&j===0?1:0,i===0&&j===1?1:0);return [e.Circuit_route_ret_0(c),e.Circuit_route_ret_1(c)];});});}
const a=run();if(JSON.stringify(a)!==JSON.stringify(run()))throw Error('Reset mismatch');console.log(JSON.stringify(a));
'''],input=json.dumps({"source":js,"n":n}).encode(),timeout=30)
        jsout=np.asarray(json.loads(raw))
        subprocess.run([COMPILER,"-ccode","-o","circuit","Circuit.vult"],cwd=p,check=True,capture_output=True,timeout=30)
        (p/"host.cpp").write_text('''#include <iostream>
#include <iomanip>
#include "circuit.h"
int main(int argc,char** argv){int n=std::stoi(argv[1]);
for(int side=0;side<2;side++){Circuit_route_type c;Circuit_route_init(c);
for(int i=0;i<n;i++){Circuit_route(c,i==0&&side==0?1.f:0.f,i==0&&side==1?1.f:0.f);
std::cout<<std::setprecision(9)<<Circuit_route_ret_0(c)<<" "<<Circuit_route_ret_1(c)<<"\\n";}}}
''')
        subprocess.run([shutil.which("c++"),"-O2","-std=c++17","-ffp-contract=off","-I",str(ROOT/"plugins"),"circuit.cpp","host.cpp","-o","host"],cwd=p,check=True,capture_output=True,timeout=30)
        raw=subprocess.check_output([p/"host",str(n)],timeout=30)
        if raw!=subprocess.check_output([p/"host",str(n)],timeout=30):raise ValueError("Native reset mismatch.")
        native=np.asarray([[float(v) for v in row.split()] for row in raw.decode().splitlines()]).reshape(2,n,2)
    if jsout.shape!=(2,n,2) or not np.isfinite(jsout).all() or not np.isfinite(native).all():
        raise ValueError("Invalid compiled output.")
    return jsout,native


def measure(directory,model_path):
    audit(source_review(directory)["ledger"]);fits=qualified_fits()
    model=translate_linear_poly(model_bytes(model_path,TL074_SHA))
    cases=[];decks={}
    for rail,frac,j2 in itertools.product((12,15),FRACTIONS,(False,True)):
        key=f"{rail}-{frac[0]}-{int(j2)}";cases.append((key,rail,frac,j2))
        for driver in (1,2):decks[f"{key}-{driver}"]=vendor_deck(model,(True,True,j2),frac,driver,rail)
    rows=[];impl=[]
    for rate in RATES:
        fs=[f for f in FREQS if f<rate/2]
        mapped=[rate/np.pi*np.tan(np.pi*f/rate) for f in fs]
        rf=sorted(set(fs+[m for m in mapped if m<=40000]))
        ref=ac_responses(decks,rf,probes=("out1","out2"))
        angle=np.exp(-2j*np.pi*np.outer(np.asarray(fs)/rate,np.arange(N)))
        for key,rail,frac,j2 in cases:
            js,native=render(joint_source(fits,rail,(True,True,j2),frac,rate))
            impl.append({"rate":rate,"rail_v":rail,"gain_fraction":frac,"jack2_patched":j2,
                         "max_JS_native_impulse_error_v":float(np.max(abs(js-native))),
                         "max_JS_tail_v":float(np.max(abs(js[:,-64:,:]))),
                         "max_native_tail_v":float(np.max(abs(native[:,-64:,:])))})
            for driver in (1,2):
                target=np.asarray(ref[f"{key}-{driver}"])
                for side in (1,2):
                    k=(rail,tuple(frac),j2,driver,side)
                    active=k in fits
                    for j,f in enumerate(fs):
                        vjs=angle[j]@js[driver-1,:,side-1];vn=angle[j]@native[driver-1,:,side-1]
                        row={"rate":rate,"rail_v":rail,"gain_fraction":frac,"jack2_patched":j2,"driver":driver,
                             "output":side,"nominal_hz":f,"mapped_hz":float(mapped[j]),"active":active}
                        if active:
                            b,a=coefficients(fits[k],rate);z=np.exp(-2j*np.pi*f/rate)
                            theory=np.polynomial.polynomial.polyval(z,b)/np.polynomial.polynomial.polyval(z,a)
                            row.update(JS_formula_abs_error=float(abs(vjs-theory)),native_formula_abs_error=float(abs(vn-theory)))
                        for label,fref in (("nominal",f),("mapped",mapped[j])):
                            if fref>40000:row[label]={"status":"outside_fit_coverage"};continue
                            h=target[rf.index(fref),side-1]
                            if not active:
                                row[label]={"JS_idle_v":float(abs(vjs)),"native_idle_v":float(abs(vn)),
                                            "JS_pass":bool(abs(vjs)<=IDLE_LIMIT and abs(h)<=IDLE_LIMIT),
                                            "native_pass":bool(abs(vn)<=IDLE_LIMIT and abs(h)<=IDLE_LIMIT)}
                            else:
                                errors=[]
                                for v in (vjs,vn):
                                    t=v/h;errors.append([float(abs(20*np.log10(abs(t)))),float(abs(np.angle(t,deg=True)))])
                                row[label]={"JS":errors[0],"native":errors[1],
                                            "JS_pass":all(x<=lim for x,lim in zip(errors[0],LIMITS)),
                                            "native_pass":all(x<=lim for x,lim in zip(errors[1],LIMITS))}
                        rows.append(row)
    return {"scope":"actual_dual_attenuverter_fixed_finite_signal_discrete_only","rates":RATES,"frequency_hz":FREQS,
            "impulse_samples":N,"limits_db_deg":LIMITS,"idle_limit_v":IDLE_LIMIT,
            "nyquist_refusals":[{"rate":rate,"frequency_hz":f} for rate in RATES for f in FREQS if f>=rate/2],
            "observations":rows,"implementation":impl,"whole_circuit_DSP_qualified":False,
            "actual_reference_qualified":False,"original_vendor_model_qualified":False,"physical_fidelity":"not_run"}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    p.add_argument("--tl074",type=Path,required=True);a=p.parse_args()
    print(json.dumps(measure(a.directory,a.tl074),indent=2,allow_nan=False))
