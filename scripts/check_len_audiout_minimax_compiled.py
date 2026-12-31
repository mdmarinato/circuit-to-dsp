"""Selected actual compiled high-rate circuit-independent relative map.

Sustained synthetic signals; internal-rate streaming spectral measurement,
not a resampled 48 kHz host, real-time performance test or plugin.
"""
import argparse
from hashlib import sha256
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
from scripts.check_len_audiout_coherent_discrete import group,candidates,FRACTIONS,FIXTURES,LOADS,expand,loaded,vendor_deck,source_review,model_bytes,TL072_SHA,TL074_SHA,translate_linear_poly
from scripts.check_len_audiout_minimax import scales,ordinary
from scripts.check_len_mixer2_signal_fit import SCALE_HZ
from scripts.check_len_mixer2_native_precision import widen,COMPILER
from scripts.check_len_mixer2_discrete import verdict
from scripts.spice_decks import ac_responses

RATE=3072000
TONES=((240,2570,13690),(790,7610,19630))
AMPS=(.10,.06,.04)
SETTLE=3*RATE
WINDOW=RATE//10
PORTS=("positive","negative","differential","common")
PROBES=("lpos","lneg","rpos","rneg")
MODES=("native_float","wide_float_literals","wide_decimal_literals")


def sections(fit):
    b=np.asarray(fit["numerator"]);a=np.asarray(fit["denominator"])
    if fit["status"]!="fit" or len(a) not in (5,6) or len(b)!=len(a)-1 or a[0]!=1:
        raise ValueError("Require frozen proper coherent fit.")
    z=np.polynomial.polynomial.polyroots(b);p=np.polynomial.polynomial.polyroots(a)
    if len(z)!=len(b)-1 or len(p)!=len(a)-1 or np.any(p.real>=0):raise ValueError("Unstable original fit.")
    k=scales(RATE)["relative_minimax"]*RATE/(math.pi*SCALE_HZ)
    zd=(k+z)/(k-z);pd=(k+p)/(k-p)
    gain=b[-1]/a[-1]*np.prod(k-z)/np.prod(k-p)
    if np.any(abs(pd)>=1) or not np.isfinite(gain) or abs(gain.imag)>1e-8*max(abs(gain.real),1e-30) or gain.real==0:
        raise ValueError("Discrete root or gain refused.")
    zg=group(np.r_[zd,-1]);pg=group(pd)
    if [len(v) for v in zg]!=[len(v) for v in pg]:raise ValueError("Section order differs.")
    scale=abs(gain.real)**(1/len(pg));out=[]
    for j,(zz,pp) in enumerate(zip(zg,pg)):
        num=np.poly(zz);den=np.poly(pp)
        if np.max(abs(num.imag))>1e-9 or np.max(abs(den.imag))>1e-9:raise ValueError("Non-real section.")
        out.append((np.pad(num.real*scale*(math.copysign(1,gain.real) if j==0 else 1),(0,3-len(num))),
                    np.pad(den.real,(0,3-len(den)))))
    return out


def source(fits,q,rail,fixture):
    lines=["// Separate relative minimax internal-rate diagnostic only.","fun route(x0:real,x1:real) {"]
    paths=[]
    for d,side in enumerate(("left","right")):
        for port in ("differential","common"):
            p=f"s{d}{port[0]}";ss=sections(fits[q,d,rail,fixture,side,port]);paths.append((p,d,ss))
            for j,_ in enumerate(ss):lines.extend((f"  mem {p}a{j};",f"  mem {p}b{j};"))
    for p,d,ss in paths:
        x=f"x{d}"
        for j,(b,a) in enumerate(ss):
            y=f"{p}q{j}"
            lines.extend((f"  val {y} = {b[0]:.17e} * {x} + {p}a{j};",
                          f"  {p}a{j} = {b[1]:.17e} * {x} - {a[1]:.17e} * {y} + {p}b{j};",
                          f"  {p}b{j} = {b[2]:.17e} * {x} - {a[2]:.17e} * {y};"))
            x=y
        lines.append(f"  val {p} = {x};")
    outputs=[]
    for d in range(2):
        common=f"s{d}c";diff=f"s{d}d";outputs.extend((f"{common}+0.5*{diff}",f"{common}-0.5*{diff}",diff,common))
    lines.extend(("  return ("+",".join(outputs)+");","}",
                  "fun process(x:real):real { val (a,b,c,d,e,f,g,h)=route(x,0.0); return a; }",
                  "fun noteOn(note:int, velocity:int, channel:int) {}","fun noteOff(note:int, channel:int) {}",
                  "fun controlChange(control:int, value:int, channel:int) {}"))
    return "\n".join(lines)+"\n"


def harness(mode):
    kind="float" if mode=="native_float" else "double"
    return f'''#include <iostream>
#include <iomanip>
#include <cmath>
#include <complex>
#include "circuit.h"
constexpr int RATE={RATE}, SETTLE={SETTLE}, WINDOW={WINDOW};
constexpr double PI=3.14159265358979323846264338327950288;
constexpr double freq[6]={{{",".join(str(v) for fs in TONES for v in fs)}}};
constexpr double amp[3]={{{",".join(str(v) for v in AMPS)}}};
int main(){{
 Circuit_route_type c;Circuit_route_init(c);
 std::complex<double> input[6][2]{{}},out[6][8]{{}};
 for(int i=0;i<SETTLE+WINDOW;i++){{
   double t=double(i)/RATE;
   double ramp=t<.1?.5-.5*std::cos(PI*t/.1):1.;
   double x[2]={{0.,0.}};
   for(int d=0;d<2;d++)for(int j=0;j<3;j++)x[d]+=ramp*amp[j]*std::sin(2*PI*freq[d*3+j]*t);
   {kind} a=static_cast<{kind}>(x[0]),b=static_cast<{kind}>(x[1]);
   Circuit_route(c,a,b);
   double v[8]={{{",".join(f"Circuit_route_ret_{j}(c)" for j in range(8))}}};
   for(auto y:v)if(!std::isfinite(y)){{std::cout<<"nonfinite "<<i<<"\\n";return 0;}}
   if(i>=SETTLE)for(int j=0;j<6;j++){{
     auto w=std::polar(1.0,-2*PI*freq[j]*t)/double(WINDOW);
     input[j][0]+=w*double(a);input[j][1]+=w*double(b);
     for(int k=0;k<8;k++)out[j][k]+=w*v[k];
   }}
 }}
 std::cout<<std::setprecision(17);
 for(int j=0;j<6;j++){{
  for(auto v:input[j])std::cout<<v.real()<<" "<<v.imag()<<" ";
  for(auto v:out[j])std::cout<<v.real()<<" "<<v.imag()<<" ";
  std::cout<<"\\n";
 }}
}}
'''


def capture(src):
    with TemporaryDirectory() as tmp:
        w=Path(tmp);(w/"Circuit.vult").write_text(src)
        subprocess.run([COMPILER,"-ccode","-o","circuit","Circuit.vult"],cwd=w,check=True,capture_output=True,timeout=30)
        names=("circuit.cpp","circuit.h","circuit.tables.h");raw={k:(w/k).read_text() for k in names}
        if "vultin_" in raw["circuit.cpp"] or "float " not in raw["circuit.h"]:raise ValueError("Unexpected generated code.")
        out={}
        for mode in MODES:
            generated=raw if mode=="native_float" else {k:widen(v,mode=="wide_float_literals") for k,v in raw.items()}
            for k,v in generated.items():(w/k).write_text(v)
            host=harness(mode);(w/"host.cpp").write_text(host)
            subprocess.run([shutil.which("c++"),"-O2","-std=c++17","-ffp-contract=off","-I",str(ROOT/"plugins"),"circuit.cpp","host.cpp","-o","host"],
                           cwd=w,check=True,capture_output=True,timeout=30)
            payload=subprocess.check_output([w/"host"],timeout=90)
            if payload!=subprocess.check_output([w/"host"],timeout=90):raise ValueError("Exact reset differs.")
            common={"generated_sha256":{k:sha256(v.encode()).hexdigest() for k,v in generated.items()},
                    "host_sha256":sha256(host.encode()).hexdigest(),"reset_exact":True}
            if payload.startswith(b"nonfinite"):
                out[mode]={**common,"status":"refused_nonfinite","sample":int(payload.decode().split()[1])};continue
            trace=np.asarray([[float(v) for v in line.split()] for line in payload.decode().splitlines()])
            if trace.shape!=(6,20) or not np.isfinite(trace).all():raise ValueError("Invalid spectral capture.")
            c=trace[:,::2]+1j*trace[:,1::2]
            out[mode]={**common,"status":"observed","input":c[:,:2],"output":c[:,2:]}
        return out


def measure(directory,path72,path74):
    if source_review(directory)["coverage"]["observed_contact_count"]!=199:raise ValueError("Source ledger differs.")
    fits=candidates();m72=translate_linear_poly(model_bytes(path72,TL072_SHA));m74=translate_linear_poly(model_bytes(path74,TL074_SHA))
    q=FRACTIONS[0];rail=12;fixture=FIXTURES[1]
    f=[hz for fs in TONES for hz in fs]
    mapped=scales(RATE)["relative_minimax"]*ordinary(f,RATE)
    grid=sorted(set(f)|set(mapped.tolist()))
    actual=ac_responses({str(d):loaded(vendor_deck(m72,m74,(True,True),q,d,LOADS[0],rail),fixture) for d in range(2)},grid,probes=PROBES)
    src=source(fits,q,rail,fixture);captures=capture(src)
    rows=[]
    for drv,fs in enumerate(TONES):
        ref=expand(np.asarray(actual[str(drv)]))
        for hz in fs:
            k=f.index(hz)
            for j in range(2):
                active=j==drv
                for p,port in enumerate(PORTS):
                    row={"driver":drv,"side":j,"active":active,"port":port,"hz":hz,"mapped_hz":float(mapped[k])}
                    for mode,v in captures.items():
                        if v["status"]!="observed":
                            row[mode+"_nominal"]={"pass":False,"reason":v["status"]}
                            row[mode+"_mapped"]={"pass":False,"reason":v["status"]};continue
                        d=v["input"][k,drv];z=v["output"][k,j*4+p]
                        if abs(d)<.01:raise ValueError("Missing intended stimulus.")
                        for method,g in (("nominal",hz),("mapped",float(mapped[k]))):
                            row[mode+"_"+method]=verdict(z/d,ref[j][grid.index(g),p],active)
                    rows.append(row)
    witnesses={}
    for mode,v in captures.items():
        witnesses[mode]={k:x for k,x in v.items() if k not in ("input","output")}
        if v["status"]=="observed":witnesses[mode]["max_cross_input_tone_v"]=float(max(abs(v["input"][k,1-(k//3)]) for k in range(6)))
    return {"scope":"selected_actual_internal_rate_relative_minimax_compiled_sustained_diagnostic_only",
            "rate":RATE,"scale":scales(RATE)["relative_minimax"],"tones_hz":TONES,"settle_samples":SETTLE,"window_samples":WINDOW,
            "source_sha256":sha256(src.encode()).hexdigest(),"capture":witnesses,"rows":rows,
            "refit":False,"real_resampling_qualified":False,"actual_lm4808_qualified":False,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    p.add_argument("--tl072",type=Path,required=True);p.add_argument("--tl074",type=Path,required=True)
    a=p.parse_args();print(json.dumps(measure(a.directory,a.tl072,a.tl074),separators=(",",":"),allow_nan=False))
