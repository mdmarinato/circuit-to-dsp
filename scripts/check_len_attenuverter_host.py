"""Actual fixed-mask causal 48 kHz two-input/two-output diagnostic.

Frozen translated vendor small-signal fits, ideal reference boundary. Eightfold
actual interpolation and decimation, independent wire transfer, and separate
absolute/delay-aligned and wire-relative verdicts. Not a whole device.
"""
import argparse
import itertools
import json
from pathlib import Path
import subprocess
import sys
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_len_attenuverter_discrete import joint_source,qualified_fits,FRACTIONS,source_review,audit,vendor_deck,model_bytes,TL074_SHA,translate_linear_poly,ac_responses,LIMITS,IDLE_LIMIT
from scripts.check_len_attenuverter_mask_holdout import predict
from scripts.check_len_adder_host import js_compile,native_render,verdict
from scripts.check_native_polyphase_host import native_executable
from scripts import check_oversampled_host_fidelity as direct
from scripts import check_polyphase_host_fidelity as poly

BASE=48000
FACTOR=8
N=2048
FREQS=(125,500,1000,2000,5000,10000,15000,20000)
MINIMAX_HOLDOUT=(180,745,3100,8750,15550,19025)


def harness():
    taps=",".join(f"{v:.17e}" for v in direct.taps(FACTOR))
    return f'''#include <array>
#include <cmath>
#include <cstdio>
#include <cstring>
#include "circuit.h"
constexpr int L={FACTOR}, H={len(direct.taps(FACTOR))};
constexpr double taps[H]={{{taps}}};
struct Host {{
 Circuit_route_type ctx;
 std::array<std::array<double,65>,2> xhist{{}};
 std::array<std::array<double,H>,2> yhist{{}};
 int xi=0,yi=0;
 Host(){{Circuit_route_init(ctx);}}
 std::array<double,2> process(const std::array<float,2>& x,bool wire){{
  for(int j=0;j<2;j++)xhist[j][xi]=x[j];
  std::array<double,2> out{{}};
  for(int p=0;p<L;p++){{
   double in[2]={{0,0}};
   for(int k=p;k<H;k+=L){{int index=(xi-(k-p)/L+65)%65;
    for(int j=0;j<2;j++)in[j]+=L*taps[k]*xhist[j][index];}}
   std::array<double,2> y;
   if(wire)y={{in[0]+in[1],in[0]+in[1]}};
   else{{Circuit_route(ctx,float(in[0]),float(in[1]));y={{Circuit_route_ret_0(ctx),Circuit_route_ret_1(ctx)}};}}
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
 std::array<float,2> x;Host host;
 while(std::scanf("%f %f",&x[0],&x[1])==2){{
   for(auto v:x)if(!std::isfinite(v))return 3;
   auto y=host.process(x,wire);
   for(auto v:y)if(!std::isfinite(v))return 4;
   std::printf("%.17g %.17g\\n",y[0],y[1]);
 }}
 return 0;
}}
'''


def js_render(code,x,blocks=None,wire=False):
    high=np.column_stack([poly.interpolate(x[:,i],FACTOR,blocks) for i in range(2)])
    if wire:
        summed=high.sum(axis=1);y=np.column_stack((summed,summed))
    else:
        raw=subprocess.check_output(["node","-e",'''
const {code,high}=JSON.parse(require('fs').readFileSync(0,'utf8')),e={};new Function(code).call(e);
const c=e.Circuit_route_init();console.log(JSON.stringify(high.map(row=>{e.Circuit_route(c,...row);return [e.Circuit_route_ret_0(c),e.Circuit_route_ret_1(c)];})));
'''],input=json.dumps({"code":code,"high":high.tolist()}).encode(),timeout=30)
        y=np.asarray(json.loads(raw))
    if y.shape!=(len(high),2) or not np.isfinite(y).all():raise ValueError("Invalid JS host output.")
    return np.column_stack([poly.decimate(y[:,i],FACTOR,blocks) for i in range(2)])


def measure(directory,model_path,smoke=False,*,mapping="ordinary"):
    if mapping not in ("ordinary","minimax_20k_8x"):raise ValueError("Unreviewed host mapping.")
    freqs=FREQS if mapping=="ordinary" else tuple(sorted(FREQS+MINIMAX_HOLDOUT))
    audit(source_review(directory)["ledger"]);fits=qualified_fits()
    model=translate_linear_poly(model_bytes(model_path,TL074_SHA))
    cases=list(itertools.product((12,15),itertools.product((False,True),repeat=3),FRACTIONS))
    if smoke:cases=[(12,(True,False,False),FRACTIONS[0])]
    decks={f"{i}-{driver}":vendor_deck(model,mask,fractions,driver,rail)
           for i,(rail,mask,fractions) in enumerate(cases) for driver in (1,2)}
    refs=ac_responses(decks,freqs,probes=("out1","out2"))
    rows=[];hosts=[];angle=np.exp(-2j*np.pi*np.outer(np.asarray(freqs)/BASE,np.arange(N)))
    align=direct.alignment(freqs,FACTOR)
    for i,(rail,mask,fractions) in enumerate(cases):
        source=joint_source(fits,rail,mask,fractions,BASE*FACTOR,mapping=mapping);code=js_compile(source)
        with native_executable(source,BASE*FACTOR,harness=harness()) as (exe,identity):
            peak=wire_peak=partition=0.
            for driver in (1,2):
                x=np.zeros((N,2));x[0,driver-1]=1
                js=js_render(code,x);jb=js_render(code,x,direct.partition(N))
                native=native_render(exe,x);wire=js_render(code,x,wire=True);nw=native_render(exe,x,wire=True)
                if not np.array_equal(native,native_render(exe,x)):raise ValueError("Native reset mismatch")
                peak=max(peak,float(np.max(abs(js-native))))
                wire_peak=max(wire_peak,float(np.max(abs(wire-nw))))
                partition=max(partition,float(np.max(abs(js-jb))))
                if any(np.argmax(abs(w[:,s]))!=direct.DELAY for w in (wire,nw) for s in (0,1)):
                    raise ValueError("Wire delay mismatch")
                reference=np.asarray(refs[f"{i}-{driver}"])
                active=np.max(abs(predict(fits,rail,mask,fractions,driver)),axis=0)>IDLE_LIMIT
                for j,f in enumerate(freqs):
                    for s in (0,1):
                        target=reference[j,s];jv=angle[j]@js[:,s];nv=angle[j]@native[:,s]
                        jw=angle[j]@wire[:,s];nwv=angle[j]@nw[:,s]
                        row={"rail_v":rail,"mask":mask,"gain_fraction":fractions,"driver":driver,"output":s+1,
                             "hz":f,"active":bool(active[s]),"reference_abs_v":float(abs(target))}
                        if not active[s]:
                            row.update(JS_idle_v=float(abs(jv)),native_idle_v=float(abs(nv)),
                                       JS_pass=bool(abs(jv)<=IDLE_LIMIT and abs(target)<=IDLE_LIMIT),
                                       native_pass=bool(abs(nv)<=IDLE_LIMIT and abs(target)<=IDLE_LIMIT))
                        elif abs(target)>1e-15 and min(abs(jv),abs(nv),abs(jw),abs(nwv))>1e-15:
                            row.update(JS_absolute=verdict(jv*align[j],target),native_absolute=verdict(nv*align[j],target),
                                       JS_wire_relative=verdict(jv/jw,target),native_wire_relative=verdict(nv/nwv,target))
                        else:row["reason"]="Near-zero response cannot qualify a ratio"
                        rows.append(row)
            hosts.append({"rail_v":rail,"mask":mask,"gain_fraction":fractions,"extra_latency_samples":direct.DELAY,
                          "JS_native_impulse_peak":peak,"wire_peak":wire_peak,"JS_partition_peak":partition,"identities":identity})
    return {"scope":"actual_fixed_mask_causal_translated_vendor_signal_only","base_rate":BASE,"factor":FACTOR,
            "frequency_hz":freqs,"mapping":mapping,"limits_db_deg":LIMITS,"idle_limit_v":IDLE_LIMIT,"impulse_samples":N,"hosts":hosts,
            "observations":rows,"smoke_only":smoke,"whole_circuit_DSP_qualified":False,"actual_reference_qualified":False,
            "original_vendor_model_qualified":False,"physical_fidelity":"not_run"}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    p.add_argument("--tl074",type=Path,required=True);p.add_argument("--smoke",action="store_true")
    p.add_argument("--mapping",choices=("ordinary","minimax_20k_8x"),default="ordinary");a=p.parse_args()
    print(json.dumps(measure(a.directory,a.tl074,a.smoke,mapping=a.mapping),separators=(",",":"),allow_nan=False))
