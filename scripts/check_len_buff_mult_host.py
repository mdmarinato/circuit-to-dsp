"""Causal two-input/six-output 48 kHz host for the fitted follower diagnostic."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from circuit2dsp.len_buff_mult_fit import joint_source
from scripts.check_len_buff_mult_discrete import FIT,COMPILER,errors,LIMITS
from scripts.check_len_buff_mult_tl074 import verified_inputs,translate_linear_poly,deck,PROBES
from scripts.spice_decks import ac_responses
from scripts import check_oversampled_host_fidelity as direct
from scripts import check_polyphase_host_fidelity as poly
from scripts.check_native_polyphase_host import native_executable

N=2048
FREQS=(125,500,2000,5000,10000,15000,20000)
FACTORS=(1,2,4,8)
BASE=48000


def harness(factor):
    literals=",".join(f"{x:.17e}" for x in direct.taps(factor))
    outputs=",".join(f"Circuit_route_ret_{i}(ctx)" for i in range(6))
    return f'''#include <array>
#include <cmath>
#include <cstdio>
#include <cstring>
#include "circuit.h"
constexpr int L={factor}, H={len(direct.taps(factor))};
constexpr double taps[H]={{{literals}}};
struct Host {{
 Circuit_route_type ctx;
 std::array<std::array<double,65>,2> xhist{{}};
 std::array<std::array<double,H>,6> yhist{{}};
 int xi=0,yi=0;
 Host(){{Circuit_route_init(ctx);}}
 std::array<double,6> process(float a,float b,bool wire){{
  xhist[0][xi]=a;xhist[1][xi]=b;
  std::array<double,6> out{{}};
  for(int p=0;p<L;p++){{
   double in[2]={{0,0}};
   for(int k=p;k<H;k+=L){{int index=(xi-(k-p)/L+65)%65;
    for(int bus=0;bus<2;bus++)in[bus]+=L*taps[k]*xhist[bus][index];}}
   std::array<double,6> y;
   if(wire)y={{in[0],in[0],in[0],in[1],in[1],in[1]}};
   else{{Circuit_route(ctx,float(in[0]),float(in[1]));y={{ {outputs} }};}}
   for(int j=0;j<6;j++)yhist[j][yi]=y[j];
   if(p==0)for(int k=0;k<H;k++)for(int j=0;j<6;j++)out[j]+=taps[k]*yhist[j][(yi-k+H)%H];
   yi=(yi+1)%H;
  }}
  xi=(xi+1)%65;return out;
 }}
}};
int main(int argc,char**argv){{
 bool wire=argc==2 && std::strcmp(argv[1],"--wire")==0;
 if(argc>1&&!wire)return 2;
 float a,b;Host host;
 while(std::scanf("%f %f",&a,&b)==2){{
   if(!std::isfinite(a)||!std::isfinite(b))return 3;
   auto y=host.process(a,b,wire);
   for(auto v:y)if(!std::isfinite(v))return 4;
   std::printf("%.17g %.17g %.17g %.17g %.17g %.17g\\n",y[0],y[1],y[2],y[3],y[4],y[5]);
 }}
 return 0;
}}
'''


def native_render(exe,x,wire=False):
    raw=subprocess.check_output([str(exe)]+(["--wire"] if wire else []),
            input=("\n".join(f"{a:.17g} {b:.17g}" for a,b in x)+"\n").encode(),timeout=30)
    a=np.asarray([[float(v) for v in row.split()] for row in raw.decode().splitlines()])
    if a.shape!=(len(x),6) or not np.isfinite(a).all():raise ValueError("Invalid host output.")
    return a


def js_render(source,x,factor,blocks=None,wire=False):
    high=np.column_stack([poly.interpolate(x[:,i],factor,blocks) for i in range(2)])
    if wire:y=high[:,[0,0,0,1,1,1]]
    else:
        with TemporaryDirectory() as tmp:
            p=Path(tmp)/"Circuit.vult";p.write_text(source)
            code=subprocess.check_output([COMPILER,"-jscode",p],text=True,timeout=30)
            if "this.Circuit_route = function" not in code:raise ValueError("Missing generated callback.")
            raw=subprocess.check_output(["node","-e",'''
const {code,high}=JSON.parse(require('fs').readFileSync(0,'utf8')), e={};new Function(code).call(e);
const c=e.Circuit_route_init(); console.log(JSON.stringify(high.map(row=>{
 e.Circuit_route(c,...row);return Array.from({length:6},(_,i)=>e['Circuit_route_ret_'+i](c));})));
'''],input=json.dumps({"code":code,"high":high.tolist()}).encode(),timeout=30)
            y=np.asarray(json.loads(raw))
    return np.column_stack([poly.decimate(y[:,i],factor,blocks) for i in range(6)])


def measure(model,factors=FACTORS):
    fits=json.loads(FIT.read_text())["fits"]
    refs=ac_responses({f"{rail}-{side}":deck(model,(True,True),side,rail) for rail in (12,15) for side in (0,1)},FREQS,probes=PROBES)
    rows=[]; hosts=[]
    angle=np.exp(-2j*np.pi*np.outer(np.asarray(FREQS)/BASE,np.arange(N)))
    for factor in factors:
        for rail in (12,15):
            source=joint_source([r for r in fits if r["rail_v"]==rail],BASE*factor)
            with native_executable(source,BASE*factor,harness=harness(factor)) as (exe,identity):
                peak=0.;cross=0.;partition=0.;wire_peak=0
                for side in (0,1):
                    x=np.zeros((N,2));x[0,side]=1.
                    js=js_render(source,x,factor)
                    js_blocks=js_render(source,x,factor,direct.partition(N))
                    native=native_render(exe,x)
                    wire=js_render(source,x,factor,wire=True)
                    native_wire=native_render(exe,x,wire=True)
                    peak=max(peak,float(np.max(abs(js-native))))
                    wire_peak=max(wire_peak,float(np.max(abs(wire-native_wire))))
                    partition=max(partition,float(np.max(abs(js-js_blocks))))
                    cross=max(cross,float(np.max(abs(native[:,3:] if side==0 else native[:,:3]))))
                    if factor>1 and int(np.argmax(abs(wire[:,side*3])))!=direct.DELAY:
                        raise ValueError("Wire delay differs from predeclared causal delay.")
                    ref=np.asarray(refs[f"{rail}-{side}"])
                    alignment=direct.alignment(FREQS,factor)
                    for i in range(side*3,side*3+3):
                        for j,f in enumerate(FREQS):
                            target=ref[j,i+2]/ref[j,side]
                            jv=angle[j]@js[:,i]; nv=angle[j]@native[:,i]
                            jw=angle[j]@wire[:,i]; nw=angle[j]@native_wire[:,i]
                            js_abs=errors(jv*alignment[j],target); native_abs=errors(nv*alignment[j],target)
                            js_relative=errors(jv/jw,target);native_relative=errors(nv/nw,target)
                            def verdict(e):return {"error_db_deg":list(e),"pass":all(v<=lim for v,lim in zip(e,LIMITS))}
                            rows.append({"factor":factor,"rail":rail,"output":i+1,"hz":f,
                                "JS_absolute":verdict(js_abs),"native_absolute":verdict(native_abs),
                                "JS_wire_relative":verdict(js_relative),"native_wire_relative":verdict(native_relative)})
                hosts.append({"factor":factor,"rail":rail,"extra_latency_samples":direct.DELAY if factor>1 else 0,
                              "JS_native_impulse_peak":peak,"wire_peak":wire_peak,"native_cross_bus":cross,
                              "JS_partition_peak":partition,"identities":identity})
    return {"scope":"actual_causal_oversampling_host_translated_macro_followers_only",
            "base_rate":BASE,"frequency_hz":FREQS,"limits_db_deg":LIMITS,"hosts":hosts,"observations":rows,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--schematic",required=True,type=Path);p.add_argument("--model",required=True,type=Path)
    a=p.parse_args();_,model=verified_inputs(a.schematic,a.model)
    print(json.dumps(measure(translate_linear_poly(model)),indent=2,allow_nan=False))
