"""Actual compiled direct-high-rate delta numerator diagnostic, no resampler.

One predeclared dual-patched condition per LP/BP/HP. Generate independent
nominal sinusoidal voltage stimuli at each mathematical candidate's native
rate; streamed DFT accumulation in a trusted fixed harness avoids exporting
millions of samples. Neither an actual 48 kHz oversampled host nor hardware.
"""
import argparse
from contextlib import contextmanager
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_len_filter2_joint_finite import finite_deck
from scripts.check_len_filter2_switch import measure as switch_review
from scripts.check_len_adder_signal_reference import model_bytes, TL074_SHA
from scripts.check_len_buff_mult_tl074 import translate_linear_poly
from scripts.spice_decks import ac_responses
from scripts.check_len_filter2_direct_causal import verdict

RECEIPT_SHA="5e20b841d38e0bc9341f2b99fdf892369640a6bc2f5493be724729ea60af0d38"
CASES=(("lp",1536000),("bp",3072000),("hp",6144000))
FRACTION=.8
Q=.2
TONES=((130,19130),(870,17130))
AMPS=(.025,.015)
PHASES=(.19,-.31)
SETTLE_SECONDS=3
WINDOW_SECONDS=.1
FRESH_LOW_TONES=((40,19870),(90,17990))


def selected():
    raw=(ROOT/"database/source-revision-audits/len-filter2-delta-numerator-427.json").read_bytes()
    if sha256(raw).hexdigest()!=RECEIPT_SHA:raise ValueError("Exact mathematical receipt differs.")
    rows=json.loads(raw)["rows"]
    result={}
    for mode,rate in CASES:
        for c in (1,2):
            matches=[v for v in rows if (v["channel"],v["mode"],v["frequency_resistance_fraction"],v["Q_resistance_fraction"],v["rate_hz"]) == (c,mode,FRACTION,Q,rate)]
            if len(matches)!=1 or not matches[0]["binary32"]["two_holdouts_pass"]:
                raise ValueError("Exact selected mathematical gate failed.")
            result[(mode,c)]=matches[0]["delta_numerator_binary32"]
    return result


def source(sections,mode,rate):
    if (mode,rate) not in CASES:raise ValueError("Unreviewed diagnostic mode/rate.")
    lines=["// Fixed translated signal delta numerator diagnostic; no resampling or hardware.","fun route(x1:real,x2:real) {"]
    for c in (1,2):
        prev=f"x{c}"
        for i,(h,k,a,d0,d1,d2) in enumerate(sections[mode,c]):
            state=f"s{c}_{i}";u=f"u{c}_{i}";v=f"v{c}_{i}";y=f"y{c}_{i}"
            lines += [f"  mem {state}a;",f"  mem {state}b;",
                      f"  val {u} = {h:.17e} * {state}b;",
                      f"  val {v} = {h:.17e} * {prev} - {k:.17e} * {state}a - {a:.17e} * {state}b;",
                      f"  val {y} = {d0:.17e} * {state}a + {d1:.17e} * {state}b + {d2:.17e} * {v};",
                      f"  {state}a = {state}a + {u};", f"  {state}b = {state}b + {v};"]
            prev=y
    return "\n".join(lines+["  return (y1_2,y2_2);","}",
        "fun process(x:real):real { val (a,b)=route(x,0.0); return a; }",
        "fun noteOn(note:int, velocity:int, channel:int) {}","fun noteOff(note:int, channel:int) {}",
        "fun controlChange(control:int, value:int, channel:int) {}"])+"\n"


def harness(rate,tones=TONES):
    if rate not in {r for _,r in CASES} or tones not in (TONES,FRESH_LOW_TONES):raise ValueError("Unreviewed diagnostic rate or tones.")
    freqs=tuple(f for fs in tones for f in fs)
    return f"""#include <array>
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <limits>
#include "circuit.h"
static_assert(std::numeric_limits<float>::is_iec559 && std::numeric_limits<float>::digits==24);
constexpr int RATE={rate}, SETTLE={rate*SETTLE_SECONDS}, WINDOW={int(rate*WINDOW_SECONDS)};
constexpr double PI=3.14159265358979323846,F[4]={{{','.join(map(str,freqs))}}};
constexpr double A[2]={{{','.join(map(str,AMPS))}}},P[2]={{{','.join(map(str,PHASES))}}};
int main(){{
 Circuit_route_type ctx; Circuit_route_init(ctx);
 double re[4][4]={{}},im[4][4]={{}},peak[2]={{}};
 for(int i=0;i<SETTLE+WINDOW;i++){{
  double theta[4];for(int k=0;k<4;k++)theta[k]=2*PI*F[k]*i/RATE;
  float x1=float(A[0]*std::sin(theta[0]+P[0])+A[1]*std::sin(theta[1]+P[1]));
  float x2=float(A[0]*std::sin(theta[2]+P[0])+A[1]*std::sin(theta[3]+P[1]));
  Circuit_route(ctx,x1,x2);
  float y1=Circuit_route_ret_0(ctx),y2=Circuit_route_ret_1(ctx);
  if(!std::isfinite(y1)||!std::isfinite(y2))return 5;
  if(i>=SETTLE){{
   double v[4]={{x1,x2,y1,y2}};
   for(int j=0;j<2;j++)peak[j]=std::max(peak[j],std::abs(v[j+2]));
   for(int k=0;k<4;k++)for(int j=0;j<4;j++){{
    re[k][j]+=std::cos(theta[k])*v[j];im[k][j]-=std::sin(theta[k])*v[j];
   }}
  }}
 }}
 for(int k=0;k<4;k++)for(int j=0;j<4;j++)std::printf("%.17g %.17g\\n",re[k][j]/WINDOW,im[k][j]/WINDOW);
 std::printf("%.17g %.17g\\n",peak[0],peak[1]);
}}
"""


@contextmanager
def compile_exact(text,host,rate):
    if rate not in {r for _,r in CASES}:raise ValueError("Unreviewed rate.")
    cxx=shutil.which("c++");vult=ROOT/"node_modules/.bin/vultc"
    if not cxx or not vult.is_file():raise ValueError("Require pinned compiler.")
    with TemporaryDirectory(prefix="filter2-direct-high-rate-") as tmp:
        path=Path(tmp);(path/"Circuit.vult").write_text(text);(path/"host.cpp").write_text(host)
        subprocess.run([str(vult),"-samplerate",str(rate),"-ccode","-o","circuit","Circuit.vult"],
                       cwd=path,check=True,capture_output=True,timeout=30)
        subprocess.run([cxx,"-O2","-std=c++17","-ffp-contract=off","-I",str(ROOT/"plugins"),
                        "circuit.cpp","host.cpp","-o","host"],cwd=path,check=True,capture_output=True,timeout=30)
        identity={k:sha256((path/f).read_bytes()).hexdigest() for k,f in
                  (("source_sha256","Circuit.vult"),("harness_sha256","host.cpp"),
                   ("generated_cpp_sha256","circuit.cpp"),("generated_header_sha256","circuit.h"))}
        identity["compiler"]=subprocess.check_output([cxx,"--version"],text=True).splitlines()[0]
        yield path/"host",identity


def measure(directory,model_path,*,tones=TONES):
    if tones not in (TONES,FRESH_LOW_TONES):raise ValueError("Unreviewed tones.")
    switch_review(directory)
    model=translate_linear_poly(model_bytes(model_path,TL074_SHA))
    sections=selected();freqs=tuple(f for fs in tones for f in fs);sorted_freq=sorted(freqs)
    refs=ac_responses({f"{mode}-{d}":finite_deck(model,(True,True),d,
              ((mode,FRACTION,Q,.25),(mode,FRACTION,Q,.25)),1000,100000,12)
              for mode,_ in CASES for d in (0,1)},sorted_freq,probes=("out1","out2"))
    rows=[];hosts=[]
    for mode,rate in CASES:
        with compile_exact(source(sections,mode,rate),harness(rate,tones),rate) as (exe,identity):
            raw=subprocess.check_output([str(exe)],timeout=150)
            repeated=subprocess.check_output([str(exe)],timeout=150)
            if raw != repeated:raise ValueError("Actual deterministic reset differs.")
        parsed=np.array([[float(x) for x in line.split()] for line in raw.decode().splitlines()])
        if parsed.shape!=(17,2) or not np.isfinite(parsed).all():raise ValueError("Incomplete complex observation.")
        values=(parsed[:16,0]+1j*parsed[:16,1]).reshape(4,4)
        hosts.append({"mode":mode,"rate_hz":rate,"identity":identity,
                      "observations_sha256":sha256(raw).hexdigest(),"repeat_exact":True,"peak_v":parsed[-1].tolist(),
                      "settle_samples":rate*SETTLE_SECONDS,"window_samples":int(rate*WINDOW_SECONDS)})
        for k,f in enumerate(freqs):
            d=k//2;a=values[k,d]
            if abs(a)<.007 or abs(values[k,1-d])>1e-10:raise ValueError("Independent input tone missing.")
            ref=np.asarray(refs[f"{mode}-{d}"])[sorted_freq.index(f)]
            for j in range(2):
                rows.append({"mode":mode,"rate_hz":rate,"driver":d+1,"output":j+1,"hz":f,
                    "active":d==j,**verdict(values[k,j+2]/a,ref[j],d==j)})
    return {"scope":"actual_direct_high_rate_native_delta_numerator_no_resampling","receipt_sha256":RECEIPT_SHA,
            "tones_hz":tones,"amp_v":AMPS,"settle_seconds":SETTLE_SECONDS,"window_seconds":WINDOW_SECONDS,
            "frequency_resistance_fraction":FRACTION,"Q_resistance_fraction":Q,"hosts":hosts,"observations":rows,
            "actual_resampling_qualified":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--directory",type=Path,required=True);p.add_argument("--tl074",type=Path,required=True);a=p.parse_args()
    print(json.dumps(measure(a.directory,a.tl074),sort_keys=True,separators=(",",":"),allow_nan=False))
