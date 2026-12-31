"""Actual joint Vult JS/native Bus Driver frozen signal fit diagnostic.

Four independent internal buffer states; bus terminals are aliases only
when the fixed switch is closed. Open terminal value zero is the explicitly
ground-referenced bench load, not an output-drive or impedance claim.
"""
import argparse
from hashlib import sha256
import itertools
import json
from pathlib import Path
import sys
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_len_bus_driver_holdout import (qualified_fits,STATES,SOURCE_OHMS,OUT_PROBES,source_review,audit,model_bytes,
                                                  TL074_SHA,translate_linear_poly,ac_responses,vendor_deck,LIMITS,IDLE_LIMIT)
from scripts.check_len_attenuverter_discrete import coefficients
from scripts.check_len_buff_mult_discrete import render

RATES=(48000,384000)
FREQS=(125,500,1000,5000,10000,15000,20000)
N=4096
ORDER=(1,2)
COVERAGE=40000


def joint_source(fits,rail,mask,closed,rs,rate,*,mapping="ordinary"):
    if rail not in (12,15) or tuple(mask) not in STATES or any(type(x) is not bool for x in mask) or type(closed) is not bool or rs not in SOURCE_OHMS or rate not in RATES:
        raise ValueError("Require reviewed fixed boundary.")
    lines=["// Frozen finite Bus Driver AC signal only; open bus is a grounded bench load.",
           "fun route(cv:real, gate:real) {"]
    for i in range(4):lines.extend((f"  mem d{i}a;",f"  mem d{i}b;"))
    lines.extend((f"  val x0 = {'cv' if mask[0] else '0.0'};",f"  val x1 = {'gate' if mask[1] else '0.0'};"))
    for j,port in enumerate(OUT_PROBES[:4]):
        b,a=coefficients(fits[(rail,closed,j//2,rs,port,ORDER)],rate,mapping=mapping);x=f"x{j//2}"
        lines.extend((f"  val y{j} = {b[0]:.17e} * {x} + d{j}a;",
                      f"  d{j}a = {b[1]:.17e} * {x} - {a[1]:.17e} * y{j} + d{j}b;",
                      f"  d{j}b = {b[2]:.17e} * {x} - {a[2]:.17e} * y{j};"))
    bus="y1, y3" if closed else "0.0, 0.0"
    lines.extend((f"  return (y0, y1, y2, y3, {bus});","}",
                  "fun process(x:real):real { val (a,b,c,d,e,f)=route(x,0.0); return a; }",
                  "fun noteOn(note:int, velocity:int, channel:int) {}","fun noteOff(note:int, channel:int) {}",
                  "fun controlChange(control:int, value:int, channel:int) {}"))
    return "\n".join(lines)+"\n"


def status(values,target,active):
    if not active:
        idle=float(max(abs(values),abs(target)))
        return {"idle_v":idle,"pass":idle<=IDLE_LIMIT}
    if min(abs(values),abs(target))<1e-15:return {"pass":False,"reason":"near-zero active ratio"}
    ratio=values/target;g=float(abs(20*np.log10(abs(ratio))));p=float(abs(np.angle(ratio,deg=True)))
    return {"db":g,"deg":p,"pass":g<=LIMITS[0] and p<=LIMITS[1]}


def measure(directory,model_path):
    audit(source_review(directory)["ledger"]);fits=qualified_fits()
    model=translate_linear_poly(model_bytes(model_path,TL074_SHA))
    cases=list(itertools.product((12,15),STATES,(False,True),SOURCE_OHMS))
    decks={f"{i}-{driver}":vendor_deck(model,mask,closed,driver,rs,rail)
           for i,(rail,mask,closed,rs) in enumerate(cases) for driver in (0,1)}
    rows=[];implementations=[]
    for rate in RATES:
        freq=list(FREQS);mapped=[float(rate/np.pi*np.tan(np.pi*f/rate)) for f in freq]
        grid=sorted(set(freq+[f for f in mapped if f<=COVERAGE]))
        actual=ac_responses(decks,grid,probes=OUT_PROBES)
        angles=np.exp(-2j*np.pi*np.outer(np.asarray(freq)/rate,np.arange(N)))
        for i,(rail,mask,closed,rs) in enumerate(cases):
            source=joint_source(fits,rail,mask,closed,rs,rate);js,native=render(source,n=N)
            for stream in (js,native):
                if closed:
                    if not np.array_equal(stream[:,:,4],stream[:,:,1]) or not np.array_equal(stream[:,:,5],stream[:,:,3]):
                        raise ValueError("Closed bus alias differs from internal output.")
                elif np.any(stream[:,:,4:]!=0):raise ValueError("Open loaded bus output unexpectedly nonzero.")
            common={"rate":rate,"rail_v":rail,"jack_patched":mask,"switch_closed":closed,"source_ohm":rs}
            implementations.append({**common,"source_sha256":sha256(source.encode()).hexdigest(),
                                    "JS_native_max_impulse_v":float(np.max(abs(js-native))),
                                    "JS_tail_v":float(np.max(abs(js[:,-64:,:]))),
                                    "native_tail_v":float(np.max(abs(native[:,-64:,:]))),"exact_terminal_alias_or_open_zero":True})
            for driver in (0,1):
                ref=np.asarray(actual[f"{i}-{driver}"])
                for j,port in enumerate(OUT_PROBES):
                    active=bool(mask[driver] and ((j<4 and j//2==driver) or (j>=4 and closed and j-4==driver)))
                    for label,target_freq in (("nominal",freq),("mapped",mapped)):
                        for name,trace in (("JS",js),("native",native)):
                            errors=[];outside=[]
                            for k,f in enumerate(target_freq):
                                if f>COVERAGE:outside.append(freq[k]);continue
                                got=angles[k]@trace[driver,:,j];target=ref[grid.index(f),j]
                                errors.append((freq[k],status(got,target,active)))
                            rows.append({**common,"driver":driver,"port":port,"active":active,"comparison":label,"implementation":name,
                                         "observed":len(errors),"passed":sum(v["pass"] for _,v in errors),
                                         "outside_coverage_nominal_hz":outside,
                                         "max_db":max((v.get("db",0) for _,v in errors),default=0),
                                         "max_deg":max((v.get("deg",0) for _,v in errors),default=0),
                                         "max_idle_v":max((v.get("idle_v",0) for _,v in errors),default=0),
                                         "refusals":[{"nominal_hz":f,**v} for f,v in errors if not v["pass"]]})
    return {"scope":"actual_joint_bus_driver_fixed_finite_signal_discrete_only","frequency_hz":FREQS,"rates":RATES,
            "basis_cases_per_rate":len(cases)*2,"impulse_samples":N,"analog_fit_order":ORDER,"coverage_hz":COVERAGE,
            "limits_db_deg":LIMITS,"idle_limit_v":IDLE_LIMIT,"implementation":implementations,"results":rows,
            "whole_circuit_DSP_qualified":False,"actual_vendor_model_qualified":False,"physical_fidelity":"not_run"}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    p.add_argument("--tl074",type=Path,required=True);a=p.parse_args()
    print(json.dumps(measure(a.directory,a.tl074),separators=(",",":"),allow_nan=False))
