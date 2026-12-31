"""Actual binary32 input leakage attribution for the selected stereo benchmark."""
import argparse
import json
from pathlib import Path
import sys
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_len_audiout_wide_multitone import capture,stimulus,RATE,TONES,SETTLE,WINDOW,MODES,source,candidates,PROBES,PORTS,FRACTIONS,FIXTURES,LOADS,expand,loaded,vendor_deck,source_review,model_bytes,TL072_SHA,TL074_SHA,translate_linear_poly
from scripts.check_len_mixer2_discrete import verdict
from scripts.spice_decks import ac_responses


def measure(directory,path72,path74):
    if source_review(directory)["coverage"]["observed_contact_count"]!=199:raise ValueError("Original source ledger differs.")
    fits=candidates();m72=translate_linear_poly(model_bytes(path72,TL072_SHA));m74=translate_linear_poly(model_bytes(path74,TL074_SHA))
    q=FRACTIONS[0];rail=12;fixture=FIXTURES[1]
    f=sorted(hz for fs in TONES for hz in fs);mapped=[float(RATE/np.pi*np.tan(np.pi*hz/RATE)) for hz in f]
    grid=sorted(set(f)|set(mapped))
    actual=ac_responses({str(d):loaded(vendor_deck(m72,m74,(True,True),q,d,LOADS[0],rail),fixture) for d in range(2)},grid,probes=PROBES)
    ref=[expand(np.asarray(actual[str(d)])) for d in range(2)]
    original=stimulus();x=original.astype(np.float32).astype(float)
    src=source(fits,rail,q,fixture,RATE);traces,ids=capture(src,x)
    t=np.arange(SETTLE,SETTLE+WINDOW);w=np.exp(-2j*np.pi*np.outer(np.asarray(f)/RATE,t))/WINDOW
    drive=w@x[SETTLE:SETTLE+WINDOW];coeff={k:w@v for k,v in traces.items()}
    rows=[];leaks=[]
    for drv,fs in enumerate(TONES):
        for hz in fs:
            k=f.index(hz);d=drive[k,drv];other=drive[k,1-drv]
            if abs(d)<.01:raise ValueError("Missing intended stimulus tone.")
            leaks.append(float(abs(other)))
            for side in range(2):
                active=side==drv
                for p,port in enumerate(PORTS):
                    row={"driver":drv,"side":side,"active":active,"port":port,"hz":hz,"mapped_hz":mapped[k]}
                    g=grid.index(mapped[k]);target=ref[drv][side][g,p]
                    leakage=other*ref[1-drv][side][g,p]/d
                    row["independent_analog_leakage_v_per_unit"]=float(abs(leakage))
                    for mode,v in coeff.items():
                        value=v[k,side*4+p]/d
                        row[mode+"_raw"]=verdict(value,target,active)
                        row[mode+"_corrected_diagnostic"]=verdict(value-leakage,target,active)
                    rows.append(row)
    return {"scope":"selected_internal_rate_explicit_binary32_input_leakage_attribution_only",
            "rate":RATE,"tones_hz":TONES,"input_rounding_peak_v":float(np.max(abs(x-original))),
            "max_unintended_input_tone_v":max(leaks),"generated_sha256":ids,"rows":rows,"refit":False,
            "actual_lm4808_qualified":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    p.add_argument("--tl072",type=Path,required=True);p.add_argument("--tl074",type=Path,required=True)
    a=p.parse_args();print(json.dumps(measure(a.directory,a.tl072,a.tl074),separators=(",",":"),allow_nan=False))
