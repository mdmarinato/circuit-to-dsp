"""Actual causal two-input/six-output Bus Driver fixed signal host.

48 kHz external rate, 8x real interpolation/decimation and four independent
compiled states. Distinct wire paths for CV and gate. The bus port is only
an explicitly loaded observation; no drive or impedance claim when open.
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
from scripts.check_len_bus_driver_discrete import (joint_source,qualified_fits,STATES,SOURCE_OHMS,OUT_PROBES,
    source_review,audit,model_bytes,TL074_SHA,translate_linear_poly,ac_responses,vendor_deck,LIMITS,IDLE_LIMIT,status)
from scripts.check_len_buff_mult_host import harness as prior_harness,native_render
from scripts.check_len_adder_host import js_compile
from scripts.check_native_polyphase_host import native_executable
from scripts import check_oversampled_host_fidelity as direct
from scripts import check_polyphase_host_fidelity as poly

BASE=48000
FACTOR=8
N=2048
FREQS=(125,180,500,745,1000,3100,5000,8750,10000,15000,15550,19025,20000)
WIRE_ROUTES=(0,0,1,1,0,1)


def harness():
    prior=prior_harness(FACTOR)
    old="if(wire)y={in[0],in[0],in[0],in[1],in[1],in[1]};"
    if prior.count(old)!=1:raise ValueError("Wire routing seam differs.")
    return prior.replace(old,"if(wire)y={in[0],in[0],in[1],in[1],in[0],in[1]};")


def js_render(code,x,blocks=None,wire=False):
    high=np.column_stack([poly.interpolate(x[:,i],FACTOR,blocks) for i in range(2)])
    if wire:y=high[:,WIRE_ROUTES]
    else:
        raw=subprocess.check_output(["node","-e",'''
const {code,high}=JSON.parse(require('fs').readFileSync(0,'utf8')),e={};new Function(code).call(e);
const c=e.Circuit_route_init();console.log(JSON.stringify(high.map(row=>{
 e.Circuit_route(c,...row);return Array.from({length:6},(_,i)=>e['Circuit_route_ret_'+i](c));})));
'''],input=json.dumps({"code":code,"high":high.tolist()}).encode(),timeout=30)
        y=np.asarray(json.loads(raw))
    if y.shape!=(len(high),6) or not np.isfinite(y).all():raise ValueError("Invalid JS host output.")
    return np.column_stack([poly.decimate(y[:,j],FACTOR,blocks) for j in range(6)])


def alias_check(stream,closed):
    if closed:
        return np.array_equal(stream[:,4],stream[:,1]) and np.array_equal(stream[:,5],stream[:,3])
    return bool(np.all(stream[:,4:]==0))


def measure(directory,model_path):
    audit(source_review(directory)["ledger"]);fits=qualified_fits()
    model=translate_linear_poly(model_bytes(model_path,TL074_SHA))
    cases=list(itertools.product((12,15),STATES,(False,True),SOURCE_OHMS))
    refs=ac_responses({f"{i}-{driver}":vendor_deck(model,mask,closed,driver,rs,rail)
                      for i,(rail,mask,closed,rs) in enumerate(cases) for driver in (0,1)},FREQS,probes=OUT_PROBES)
    angle=np.exp(-2j*np.pi*np.outer(np.asarray(FREQS)/BASE,np.arange(N)));align=direct.alignment(FREQS,FACTOR)
    rows=[];hosts=[]
    for i,(rail,mask,closed,rs) in enumerate(cases):
        source=joint_source(fits,rail,mask,closed,rs,BASE*FACTOR);code=js_compile(source)
        with native_executable(source,BASE*FACTOR,harness=harness()) as (exe,identity):
            peak=wire_peak=partition=0.
            for driver in (0,1):
                x=np.zeros((N,2));x[0,driver]=1.
                js=js_render(code,x);jb=js_render(code,x,direct.partition(N))
                native=native_render(exe,x);wire=js_render(code,x,wire=True);nw=native_render(exe,x,wire=True)
                if not np.array_equal(native,native_render(exe,x)):raise ValueError("Native reset differs.")
                if not all(alias_check(v,closed) for v in (js,jb,native)):raise ValueError("Bus terminal relation differs.")
                peak=max(peak,float(np.max(abs(js-native))));wire_peak=max(wire_peak,float(np.max(abs(wire-nw))))
                partition=max(partition,float(np.max(abs(js-jb))))
                for j,route in enumerate(WIRE_ROUTES):
                    if route==driver:
                        if any(np.argmax(abs(v[:,j]))!=direct.DELAY for v in (wire,nw)):raise ValueError("Wire delay differs.")
                    elif np.any(wire[:,j]!=0) or np.any(nw[:,j]!=0):raise ValueError("Wire cross-channel nonzero.")
                target=np.asarray(refs[f"{i}-{driver}"])
                for j,port in enumerate(OUT_PROBES):
                    active=bool(mask[driver] and ((j<4 and j//2==driver) or (j>=4 and closed and j-4==driver)))
                    for name,trace,reference in (("JS",js,wire),("native",native,nw)):
                        for method in ("absolute","wire_relative"):
                            errors=[]
                            for k,f in enumerate(FREQS):
                                v=angle[k]@trace[:,j];r=target[k,j]
                                if active:
                                    w=angle[k]@reference[:,j]
                                    if abs(w)<1e-15:raise ValueError("Missing active wire response.")
                                    v=v*align[k] if method=="absolute" else v/w
                                errors.append((f,status(v,r,active)))
                            rows.append({"rail_v":rail,"jack_patched":mask,"switch_closed":closed,"source_ohm":rs,
                                         "driver":driver,"port":port,"active":active,"implementation":name,"method":method,
                                         "observed":len(errors),"passed":sum(v["pass"] for _,v in errors),
                                         "max_db":max(v.get("db",0) for _,v in errors),"max_deg":max(v.get("deg",0) for _,v in errors),
                                         "max_idle_v":max(v.get("idle_v",0) for _,v in errors),
                                         "refusals":[{"hz":f,**v} for f,v in errors if not v["pass"]]})
            hosts.append({"rail_v":rail,"jack_patched":mask,"switch_closed":closed,"source_ohm":rs,"delay_samples":direct.DELAY,
                          "JS_native_impulse_peak_v":peak,"JS_partition_peak":partition,"wire_peak":wire_peak,
                          "terminal_alias_or_open_zero_exact":True,"identities":identity})
    return {"scope":"actual_unmodified_mapping_causal_bus_driver_finite_signal_only","base_rate":BASE,"factor":FACTOR,
            "frequency_hz":FREQS,"limits_db_deg":LIMITS,"idle_limit_v":IDLE_LIMIT,"impulse_samples":N,"hosts":hosts,
            "results":rows,"whole_circuit_DSP_qualified":False,"actual_vendor_model_qualified":False,
            "bus_interaction_qualified":False,"physical_fidelity":"not_run"}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    p.add_argument("--tl074",type=Path,required=True);a=p.parse_args()
    print(json.dumps(measure(a.directory,a.tl074),separators=(",",":"),allow_nan=False))
