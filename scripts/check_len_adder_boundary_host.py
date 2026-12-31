"""Actual 48 kHz causal host with three exact qualified source/load boundaries.

Preserve nominal absolute and wire-relative gates separately for each factor.
All inputs plugged, fixed small-signal boundaries only; no plugin or hardware.
"""
import argparse
import json
from pathlib import Path
import sys
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_len_adder_boundary_discrete import combined_source,BOUNDARIES,FIT,ZFIT
from scripts.check_len_adder_host import N,BASE,FREQS,FACTORS,harness,native_render,js_compile,js_render,verdict
from scripts.check_len_adder_fit import LIMITS
from scripts.check_len_adder_signal_reference import checked_source,model_bytes,TL072_SHA,TL074_SHA,deck,PROBES
from scripts.check_len_buff_mult_tl074 import translate_linear_poly
from scripts.spice_decks import ac_responses
from scripts.check_native_polyphase_host import native_executable
from scripts import check_oversampled_host_fidelity as direct


def measure(m74,m72):
    fits=json.loads(FIT.read_text())["results"]
    zrows=json.loads(ZFIT.read_text())["results"]
    rows=[];hosts=[]
    angle=np.exp(-2j*np.pi*np.outer(np.asarray(FREQS)/BASE,np.arange(N)))
    for boundary in BOUNDARIES:
        src,l1,l2=boundary
        refs=ac_responses({f"{rail}-{driver}":deck(m74,m72,(True,)*6,driver,rail,source_ohm=src,loads=(l1,l2))
                          for rail in (12,15) for driver in range(1,7)},FREQS,probes=PROBES)
        for factor in FACTORS:
            for rail in (12,15):
                pop=[r for r in fits if r["rail_v"]==rail and r["denominator_order"]==3]
                z=[r["fit"] for r in zrows if r["rail_v"]==rail and r["order"]==4 and r["qualified_for_discrete_study"]]
                source=combined_source(pop,z,BASE*factor,boundary);code=js_compile(source)
                with native_executable(source,BASE*factor,harness=harness(factor)) as (exe,identity):
                    peak=0.;cross=0.;partition=0.;wire_peak=0.
                    for driver in range(1,7):
                        side=(driver-1)//3
                        x=np.zeros((N,6));x[0,driver-1]=1.
                        js=js_render(code,x,factor);js_blocks=js_render(code,x,factor,direct.partition(N))
                        native=native_render(exe,x);wire=js_render(code,x,factor,wire=True);nw=native_render(exe,x,wire=True)
                        peak=max(peak,float(np.max(abs(js-native))))
                        wire_peak=max(wire_peak,float(np.max(abs(wire-nw))))
                        partition=max(partition,float(np.max(abs(js-js_blocks))))
                        cross=max(cross,float(np.max(abs(native[:,1-side]))),float(np.max(abs(js[:,1-side]))))
                        delay=direct.DELAY if factor>1 else 0
                        if int(np.argmax(abs(wire[:,side])))!=delay or int(np.argmax(abs(nw[:,side])))!=delay:
                            raise ValueError("Wire latency differs from fixed causal delay.")
                        reference=np.asarray(refs[f"{rail}-{driver}"])
                        align=direct.alignment(FREQS,factor)
                        for j,f in enumerate(FREQS):
                            target=reference[j,side]
                            jv=angle[j]@js[:,side];nv=angle[j]@native[:,side]
                            jw=angle[j]@wire[:,side];nwv=angle[j]@nw[:,side]
                            rows.append({"boundary":boundary,"factor":factor,"rail":rail,"driver":driver,"output":side+1,"hz":f,
                                "JS_absolute":verdict(jv*align[j],target),"native_absolute":verdict(nv*align[j],target),
                                "JS_wire_relative":verdict(jv/jw,target),"native_wire_relative":verdict(nv/nwv,target)})
                    hosts.append({"boundary":boundary,"factor":factor,"rail":rail,"extra_latency_samples":delay,
                                  "JS_native_impulse_peak":peak,"wire_peak":wire_peak,"cross_bus":cross,
                                  "JS_partition_peak":partition,"identities":identity})
    return {"scope":"actual_causal_host_explicit_source_and_proper_loaded_port_only",
            "base_rate":BASE,"boundaries":BOUNDARIES,"frequency_hz":FREQS,"limits_db_deg":LIMITS,
            "hosts":hosts,"observations":rows,"whole_circuit_DSP_qualified":False,
            "original_vendor_model_qualified":False,"physical_fidelity":"not_run"}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    p.add_argument("--tl074",type=Path,required=True);p.add_argument("--tl072",type=Path,required=True)
    a=p.parse_args();checked_source(a.directory)
    m74=translate_linear_poly(model_bytes(a.tl074,TL074_SHA));m72=translate_linear_poly(model_bytes(a.tl072,TL072_SHA))
    print(json.dumps(measure(m74,m72),indent=2,allow_nan=False))
