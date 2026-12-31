"""Actual Vult coherent balanced terminal/common discrete comparison.

Frozen analog fits, ordinary bilinear mapping. Preserve nominal, mapped,
recombined terminal, finite-tail and output-precision distinctions.
"""
import argparse
from hashlib import sha256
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
from scripts.check_len_audiout_coherent_fit import candidates,expand,FIXTURES,FRACTIONS,LOADS,loaded,vendor_deck,source_review,model_bytes,TL072_SHA,TL074_SHA,translate_linear_poly
from scripts.check_len_mixer2_signal_fit import SCALE_HZ
from scripts.check_len_mixer2_discrete import verdict
from scripts.check_len_mixer2_native_precision import COMPILER
from scripts.spice_decks import ac_responses

RATES=(48000,384000)
FREQS=(110,470,980,2900,6700,13700,19900)
N=32768
PROBES=("lpos","lneg","rpos","rneg")
PORTS=("positive","negative","differential","common")


def group(roots):
    todo=sorted((complex(v) for v in roots),key=lambda v:(v.real,v.imag))
    real=[];pairs=[]
    while todo:
        v=todo.pop(0)
        if abs(v.imag)<1e-10:real.append(complex(v.real,0));continue
        idx=[i for i,w in enumerate(todo) if abs(w-v.conjugate())<=1e-9*max(1.,abs(v))]
        if len(idx)!=1:raise ValueError("Non-conjugate root population.")
        pairs.append((v,todo.pop(idx[0])))
    head=[]
    if len(real)%2:head=[(real.pop(0),)]
    pairs.extend((real[i],real[i+1]) for i in range(0,len(real),2))
    return head+sorted(pairs,key=lambda p:max(abs(v) for v in p))


def sections(fit,rate):
    b=np.asarray(fit["numerator"]);a=np.asarray(fit["denominator"])
    if rate not in RATES or fit["status"]!="fit" or len(a) not in (5,6) or len(b)!=len(a)-1 or a[0]!=1:
        raise ValueError("Require frozen 3/4 or 4/5 proper fit.")
    z=np.polynomial.polynomial.polyroots(b);p=np.polynomial.polynomial.polyroots(a)
    if len(z)!=len(b)-1 or len(p)!=len(a)-1 or np.any(p.real>=0):raise ValueError("Original unstable/order loss.")
    k=rate/(math.pi*SCALE_HZ)
    zd=(k+z)/(k-z);pd=(k+p)/(k-p)
    gain=b[-1]/a[-1]*np.prod(k-z)/np.prod(k-p)
    if np.any(abs(pd)>=1) or not np.isfinite(gain) or abs(gain.imag)>1e-8*max(abs(gain.real),1e-30) or gain.real==0:
        raise ValueError("Discrete section stability/gain refused.")
    zg=group(np.r_[zd,-1]);pg=group(pd)
    if [len(v) for v in zg]!=[len(v) for v in pg]:raise ValueError("Section order differs.")
    scale=abs(gain.real)**(1/len(pg));out=[]
    for j,(zz,pp) in enumerate(zip(zg,pg)):
        num=np.poly(zz);den=np.poly(pp)
        if np.max(abs(num.imag))>1e-9 or np.max(abs(den.imag))>1e-9:raise ValueError("Non-real section.")
        b=np.pad(num.real*scale*(math.copysign(1,gain.real) if j==0 else 1),(0,3-len(num)))
        a=np.pad(den.real,(0,3-len(den)))
        out.append((b,a))
    return out


def source(fits,rail,q,fixture,rate):
    lines=["// Frozen balanced diff/common path, no actual LM4808 or physical claim.","fun route(x0:real,x1:real) {"]
    paths=[]
    for drv,side in enumerate(("left","right")):
        for port in ("differential","common"):
            p=f"s{drv}{port[0]}";ss=sections(fits[(q,drv,rail,fixture,side,port)],rate);paths.append((p,drv,ss))
            for j,_ in enumerate(ss):lines.extend((f"  mem {p}a{j};",f"  mem {p}b{j};"))
    for p,drv,ss in paths:
        x=f"x{drv}"
        for j,(b,a) in enumerate(ss):
            y=f"{p}q{j}"
            lines.extend((f"  val {y} = {b[0]:.17e} * {x} + {p}a{j};",
                          f"  {p}a{j} = {b[1]:.17e} * {x} - {a[1]:.17e} * {y} + {p}b{j};",
                          f"  {p}b{j} = {b[2]:.17e} * {x} - {a[2]:.17e} * {y};"))
            x=y
        lines.append(f"  val {p} = {x};")
    outputs=[]
    for j in range(2):
        d=f"s{j}d";c=f"s{j}c";outputs.extend((f"{c}+0.5*{d}",f"{c}-0.5*{d}",d,c))
    lines.extend(("  return ("+",".join(outputs)+");","}",
                  "fun process(x:real):real { val (a,b,c,d,e,f,g,h)=route(x,0.0); return a; }",
                  "fun noteOn(note:int, velocity:int, channel:int) {}","fun noteOff(note:int, channel:int) {}",
                  "fun controlChange(control:int, value:int, channel:int) {}"))
    return "\n".join(lines)+"\n"


def capture(src,n=N):
    if sys.byteorder!="little":raise ValueError("Require explicit little endian capture.")
    with TemporaryDirectory() as tmp:
        w=Path(tmp);p=w/"Circuit.vult";p.write_text(src)
        js=subprocess.check_output([COMPILER,"-jscode",p],text=True,timeout=30)
        raw=subprocess.check_output(["node","-e",'''
const {source,n}=JSON.parse(require('fs').readFileSync(0,'utf8')),e={};
new Function(source).call(e);
function run(){const a=new Float64Array(2*n*8);for(let drv=0;drv<2;drv++){const c=e.Circuit_route_init();
for(let i=0;i<n;i++){e.Circuit_route(c,+(i===0&&drv===0),+(i===0&&drv===1));
for(let j=0;j<8;j++)a[(drv*n+i)*8+j]=e['Circuit_route_ret_'+j](c);}}return Buffer.from(a.buffer);}
const a=run();if(!a.equals(run()))throw Error('Reset mismatch');process.stdout.write(a);
'''],input=json.dumps({"source":js,"n":n}).encode(),timeout=60)
        jsout=np.frombuffer(raw,dtype="<f8").reshape(2,n,8)
        subprocess.run([COMPILER,"-ccode","-o","circuit","Circuit.vult"],cwd=w,check=True,capture_output=True,timeout=30)
        (w/"host.cpp").write_text('''#include <iostream>
#include "circuit.h"
int main(int argc,char** argv){int n=std::stoi(argv[1]);for(int drv=0;drv<2;drv++){
Circuit_route_type c;Circuit_route_init(c);
for(int i=0;i<n;i++){Circuit_route(c,(i==0&&drv==0)?1.f:0.f,(i==0&&drv==1)?1.f:0.f);
double a[8]={'''+",".join(f"Circuit_route_ret_{j}(c)" for j in range(8))+'''};
std::cout.write(reinterpret_cast<const char*>(a),sizeof(a));}}}
''')
        subprocess.run([shutil.which("c++"),"-O2","-std=c++17","-ffp-contract=off","-I",str(ROOT/"plugins"),
                        "circuit.cpp","host.cpp","-o","host"],cwd=w,check=True,capture_output=True,timeout=30)
        raw=subprocess.check_output([w/"host",str(n)],timeout=60)
        if raw!=subprocess.check_output([w/"host",str(n)],timeout=60):raise ValueError("Native exact reset differs.")
        native=np.frombuffer(raw,dtype="<f8").reshape(2,n,8)
        if not np.isfinite(jsout).all() or not np.isfinite(native).all() or not np.array_equal(native,native.astype(np.float32).astype(float)):
            raise ValueError("Invalid exact capture.")
        return jsout,native


def measure(directory,path72,path74):
    if source_review(directory)["coverage"]["observed_contact_count"]!=199:raise ValueError("Original source ledger differs.")
    fits=candidates();m72=translate_linear_poly(model_bytes(path72,TL072_SHA));m74=translate_linear_poly(model_bytes(path74,TL074_SHA))
    configs=list(itertools.product(FRACTIONS,(12,15),FIXTURES))
    rows,hosts=[],[]
    for rate in RATES:
        mapped=[float(rate/np.pi*np.tan(np.pi*f/rate)) for f in FREQS]
        grid=sorted(set(FREQS)|{f for f in mapped if f<=40000})
        decks={f"{i}-{d}":loaded(vendor_deck(m72,m74,(True,True),q,d,LOADS[0],rail),fix)
               for i,(q,rail,fix) in enumerate(configs) for d in range(2)}
        actual=ac_responses(decks,grid,probes=PROBES)
        angle=np.exp(-2j*np.pi*np.outer(np.asarray(FREQS)/rate,np.arange(N)))
        for i,(q,rail,fix) in enumerate(configs):
            src=source(fits,rail,q,fix,rate);js,native=capture(src)
            common={"pot_resistance_fractions":q,"rail_v":rail,"load_fixture_ohm":fix,"rate":rate}
            hosts.append({**common,"source_sha256":sha256(src.encode()).hexdigest(),
                          "max_JS_native_impulse_v":float(np.max(abs(js-native))),
                          "JS_final64_v":float(np.max(abs(js[:,-64:,:]))),
                          "native_final64_v":float(np.max(abs(native[:,-64:,:])))})
            for drv in range(2):
                ref=expand(np.asarray(actual[f"{i}-{drv}"]))
                for j,side in enumerate(("left","right")):
                    active=drv==j
                    for k,hz in enumerate(FREQS):
                        for p,port in enumerate(PORTS):
                            row={**common,"driver":drv,"side":side,"active":active,"port":port,"hz":hz,"mapped_hz":mapped[k]}
                            for name,trace in (("JS",js),("native",native)):
                                v=angle[k]@trace[drv,:,j*4+p]
                                recombined=None
                                if p in (2,3):
                                    a=angle[k]@trace[drv,:,j*4];b=angle[k]@trace[drv,:,j*4+1]
                                    recombined=a-b if p==2 else (a+b)/2
                                for kind,f in (("nominal",hz),("mapped",mapped[k])):
                                    if f>40000:
                                        row[name+"_"+kind]={"status":"outside_mapping_coverage"}
                                        continue
                                    target=ref[j][grid.index(f),p]
                                    row[name+"_"+kind]=verdict(v,target,active)
                                    if recombined is not None:
                                        row[name+"_"+kind+"_recombined"]=verdict(recombined,target,active)
                            rows.append(row)
    return {"scope":"actual_vult_coherent_balanced_discrete_open_ideal_headphone_boundary",
            "rates":RATES,"frequencies_hz":FREQS,"impulse_samples":N,"native_transport":"exact_binary32_widened_little_endian",
            "hosts":hosts,"observations":rows,"actual_lm4808_qualified":False,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    p.add_argument("--tl072",type=Path,required=True);p.add_argument("--tl074",type=Path,required=True)
    a=p.parse_args();print(json.dumps(measure(a.directory,a.tl072,a.tl074),separators=(",",":"),allow_nan=False))
