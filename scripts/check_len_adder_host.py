"""Actual causal 48 kHz six-input/two-output fitted-source host diagnostic.

Only fixed external load/source and all-plugged small-signal behavior.
Includes measured wire response (absolute and wire-relative distinct).
"""
import argparse
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from circuit2dsp.len_adder_fit import joint_source
from scripts.check_len_adder_discrete import FIT,COMPILER,LIMITS
from scripts.check_len_adder_signal_reference import checked_source,model_bytes,TL072_SHA,TL074_SHA,deck,PROBES
from scripts.check_len_buff_mult_tl074 import translate_linear_poly
from scripts.spice_decks import ac_responses
from scripts import check_oversampled_host_fidelity as direct
from scripts import check_polyphase_host_fidelity as poly
from scripts.check_native_polyphase_host import native_executable

N=2048
BASE=48000
FREQS=(125,500,1000,2000,5000,10000,15000,20000)
FACTORS=(1,2,4,8)


def harness(factor):
    taps=",".join(f"{x:.17e}" for x in direct.taps(factor))
    args=",".join(f"float(in[{i}])" for i in range(6))
    return f'''#include <array>
#include <cmath>
#include <cstdio>
#include <cstring>
#include "circuit.h"
constexpr int L={factor}, H={len(direct.taps(factor))};
constexpr double taps[H]={{{taps}}};
struct Host {{
 Circuit_route_type ctx;
 std::array<std::array<double,65>,6> xhist{{}};
 std::array<std::array<double,H>,2> yhist{{}};
 int xi=0,yi=0;
 Host(){{Circuit_route_init(ctx);}}
 std::array<double,2> process(const std::array<float,6>& x,bool wire){{
  for(int j=0;j<6;j++)xhist[j][xi]=x[j];
  std::array<double,2> out{{}};
  for(int p=0;p<L;p++){{
   double in[6]={{0,0,0,0,0,0}};
   for(int k=p;k<H;k+=L){{int index=(xi-(k-p)/L+65)%65;
    for(int j=0;j<6;j++)in[j]+=L*taps[k]*xhist[j][index];}}
   std::array<double,2> y;
   if(wire)y={{in[0]+in[1]+in[2],in[3]+in[4]+in[5]}};
   else{{Circuit_route(ctx,{args});y={{Circuit_route_ret_0(ctx),Circuit_route_ret_1(ctx)}};}}
   for(int j=0;j<2;j++)yhist[j][yi]=y[j];
   if(p==0)for(int k=0;k<H;k++)for(int j=0;j<2;j++)out[j]+=taps[k]*yhist[j][(yi-k+H)%H];
   yi=(yi+1)%H;
  }}
  xi=(xi+1)%65;return out;
 }}
}};
int main(int argc,char**argv){{
 bool wire=argc==2&&std::strcmp(argv[1],"--wire")==0;
 if(argc>1&&!wire)return 2;
 std::array<float,6> x;Host host;
 while(std::scanf("%f %f %f %f %f %f",&x[0],&x[1],&x[2],&x[3],&x[4],&x[5])==6){{
   for(auto v:x)if(!std::isfinite(v))return 3;
   auto y=host.process(x,wire);
   for(auto v:y)if(!std::isfinite(v))return 4;
   std::printf("%.17g %.17g\\n",y[0],y[1]);
 }}
 return 0;
}}
'''


def native_render(exe,x,wire=False):
    raw=subprocess.check_output([str(exe)]+(["--wire"] if wire else []),
        input=("\n".join(" ".join(f"{v:.17g}" for v in row) for row in x)+"\n").encode(),timeout=30)
    a=np.asarray([[float(v) for v in row.split()] for row in raw.decode().splitlines()])
    if a.shape!=(len(x),2) or not np.isfinite(a).all():raise ValueError("Invalid host output.")
    return a


def js_compile(source):
    with TemporaryDirectory() as tmp:
        p=Path(tmp)/"Circuit.vult";p.write_text(source)
        return subprocess.check_output([COMPILER,"-jscode",p],text=True,timeout=30)


def js_render(code,x,factor,blocks=None,wire=False):
    high=np.column_stack([poly.interpolate(x[:,i],factor,blocks) for i in range(6)])
    if wire:y=np.column_stack((high[:,:3].sum(axis=1),high[:,3:].sum(axis=1)))
    else:
        raw=subprocess.check_output(["node","-e",'''
const {code,high}=JSON.parse(require('fs').readFileSync(0,'utf8')),e={};new Function(code).call(e);
const c=e.Circuit_route_init();console.log(JSON.stringify(high.map(row=>{e.Circuit_route(c,...row);return [e.Circuit_route_ret_0(c),e.Circuit_route_ret_1(c)];})));
'''],input=json.dumps({"code":code,"high":high.tolist()}).encode(),timeout=30)
        y=np.asarray(json.loads(raw))
    if y.shape!=(len(high),2) or not np.isfinite(y).all():raise ValueError("Invalid JS host output.")
    return np.column_stack([poly.decimate(y[:,i],factor,blocks) for i in range(2)])


def verdict(x,target):
    r=x/target
    err=[float(abs(20*np.log10(abs(r)))),float(abs(np.angle(r,deg=True)))]
    return {"error_db_deg":err,"pass":all(a<=b for a,b in zip(err,LIMITS))}


def measure(m74,m72):
    fits=json.loads(FIT.read_text())["results"]
    refs=ac_responses({f"{rail}-{driver}":deck(m74,m72,(True,)*6,driver,rail)
                      for rail in (12,15) for driver in range(1,7)},FREQS,probes=PROBES)
    rows=[];hosts=[]
    angle=np.exp(-2j*np.pi*np.outer(np.asarray(FREQS)/BASE,np.arange(N)))
    for factor in FACTORS:
        for rail in (12,15):
            pop=[r for r in fits if r["rail_v"]==rail and r["denominator_order"]==3]
            source=joint_source(pop,BASE*factor); code=js_compile(source)
            with native_executable(source,BASE*factor,harness=harness(factor)) as (exe,identity):
                peak=0.;cross=0.;partition=0.;wire_peak=0.
                for driver in range(1,7):
                    side=(driver-1)//3
                    x=np.zeros((N,6));x[0,driver-1]=1.
                    js=js_render(code,x,factor);js_blocks=js_render(code,x,factor,direct.partition(N))
                    native=native_render(exe,x); wire=js_render(code,x,factor,wire=True);nw=native_render(exe,x,wire=True)
                    peak=max(peak,float(np.max(abs(js-native))))
                    wire_peak=max(wire_peak,float(np.max(abs(wire-nw))))
                    partition=max(partition,float(np.max(abs(js-js_blocks))))
                    cross=max(cross,float(np.max(abs(native[:,1-side]))),float(np.max(abs(js[:,1-side]))))
                    delay=direct.DELAY if factor>1 else 0
                    if int(np.argmax(abs(wire[:,side])))!=delay or int(np.argmax(abs(nw[:,side])))!=delay:
                        raise ValueError("Wire delay differs from fixed causal delay.")
                    reference=np.asarray(refs[f"{rail}-{driver}"])
                    align=direct.alignment(FREQS,factor)
                    for j,f in enumerate(FREQS):
                        target=reference[j,side];jv=angle[j]@js[:,side];nv=angle[j]@native[:,side]
                        jw=angle[j]@wire[:,side];nwv=angle[j]@nw[:,side]
                        rows.append({"factor":factor,"rail":rail,"driver":driver,"output":side+1,"hz":f,
                                     "JS_absolute":verdict(jv*align[j],target),"native_absolute":verdict(nv*align[j],target),
                                     "JS_wire_relative":verdict(jv/jw,target),"native_wire_relative":verdict(nv/nwv,target)})
                hosts.append({"factor":factor,"rail":rail,"extra_latency_samples":delay,"JS_native_impulse_peak":peak,
                              "wire_peak":wire_peak,"cross_bus":cross,"JS_partition_peak":partition,"identities":identity})
    return {"scope":"six_input_two_output_actual_causal_host_translated_vendor_signal_only",
            "base_rate":BASE,"frequency_hz":FREQS,"limits_db_deg":LIMITS,"hosts":hosts,"observations":rows,
            "whole_circuit_DSP_qualified":False,"original_vendor_model_qualified":False,"physical_fidelity":"not_run"}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    p.add_argument("--tl074",type=Path,required=True);p.add_argument("--tl072",type=Path,required=True)
    a=p.parse_args();checked_source(a.directory)
    m74=translate_linear_poly(model_bytes(a.tl074,TL074_SHA));m72=translate_linear_poly(model_bytes(a.tl072,TL072_SHA))
    print(json.dumps(measure(m74,m72),indent=2,allow_nan=False))
