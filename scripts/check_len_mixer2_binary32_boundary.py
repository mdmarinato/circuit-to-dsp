"""Actual causal widened host with explicit binary32 input samples.

Do not assume independently rounded multitone inputs retain mathematical
orthogonality. Measure leakage and subtract only independently measured
analog leakage in a separate diagnostic; preserve raw verdicts.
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
from scripts.check_len_mixer2_causal_multitone import capture,stimulus,TONES,SETTLE,WINDOW,TAIL,block_harness
from scripts.check_len_mixer2_causal_wide_host import BASE,FACTOR,MODES,WIDE
from scripts.check_len_mixer2_nominal_discrete import qualified_candidates,RATE
from scripts.check_len_mixer2_discrete import joint_source,verdict
from scripts.check_len_mixer2_vendor_open import vendor_deck,source_review,model_bytes,TL074_SHA,translate_linear_poly,ac_responses,FRACTIONS


def measure(directory,model_path):
    if source_review(directory)["coverage"]["observed_contact_count"]!=226:
        raise ValueError("Original source topology differs.")
    fits=qualified_candidates();model=translate_linear_poly(model_bytes(model_path,TL074_SHA))
    cases=list(itertools.product((12,15),FRACTIONS,(False,True)))
    freq=sorted(f for fs in TONES for f in fs)
    actual=ac_responses({f"{i}-{drv}":vendor_deck(model,(True,)*6,patched,q,drv,rail)
                         for i,(rail,q,patched) in enumerate(cases) for drv in range(6)},freq,probes=("out1","out2"))
    original=stimulus();x=original.astype(np.float32).astype(float)
    t=np.arange(SETTLE,SETTLE+WINDOW)
    w=np.exp(-2j*np.pi*np.outer(np.asarray(freq)/BASE,t))/WINDOW
    drive=w@x[SETTLE:SETTLE+WINDOW]
    align=np.exp(2j*np.pi*np.asarray(freq)*64/BASE)
    hosts,rows=[],[]
    leakage=[]
    for drv,fs in enumerate(TONES):
        for f in fs:
            k=freq.index(f)
            leakage.append(float(max(abs(drive[k,j]) for j in range(6) if j!=drv)))
    for i,(rail,q,patched) in enumerate(cases):
        source=joint_source(fits,rail,q,patched,RATE)
        traces,ids=capture(source,x)
        common={"rail_v":rail,"pot_resistance_fractions":q,"output1_patched":patched}
        stats={};coeff={}
        for name,modes in traces.items():
            stats[name]={};coeff[name]={}
            for mode,(joint,solo,wire) in modes.items():
                stats[name][mode]={"superposition_peak_v":float(np.max(abs(joint-sum(solo)))),
                                   "tail64_v":float(np.max(abs(joint[-64:]))),
                                   "block_partition_exact":True,"reset_exact":True}
                coeff[name][mode]=(w@joint[SETTLE:SETTLE+WINDOW],
                                   [w@v[SETTLE:SETTLE+WINDOW] for v in solo],
                                   [w@v[SETTLE:SETTLE+WINDOW] for v in wire])
        hosts.append({**common,"source_sha256":sha256(source.encode()).hexdigest(),
                      "generated_sha256":ids,"host_sha256":sha256(block_harness().encode()).hexdigest(),"statistics":stats})
        for drv,fs in enumerate(TONES):
            for f in fs:
                k=freq.index(f);d=drive[k,drv]
                if abs(d)<.02:raise ValueError("Missing input tone.")
                for j,port in enumerate(("out1","out2")):
                    active=(rail,q,patched,drv,port) in fits
                    target=actual[f"{i}-{drv}"][k][j]
                    leak=sum(drive[k,u]*actual[f"{i}-{u}"][k][j] for u in range(6) if u!=drv)
                    row={**common,"driver":drv,"port":port,"active":active,"hz":f,
                         "analog_leakage_v_per_input":float(abs(leak/d))}
                    for name,modes in coeff.items():
                        for mode,(joint,solo,wire) in modes.items():
                            ref=wire[drv][k,j]
                            if abs(ref)<.02:raise ValueError("Missing wire tone.")
                            z=joint[k,j];qv=solo[drv][k,j]
                            raw=z/d*align[k];relative=z/ref
                            row[name+"_"+mode+"_raw_absolute"]=verdict(raw,target,active)
                            row[name+"_"+mode+"_leakage_corrected_absolute"]=verdict(raw-leak/d,target,active)
                            row[name+"_"+mode+"_raw_wire_relative"]=verdict(relative if active else raw,target,active)
                            row[name+"_"+mode+"_leakage_corrected_wire_relative"]=verdict((relative if active else raw)-leak/d,target,active)
                            row[name+"_"+mode+"_solo_absolute"]=verdict(qv/d*align[k],target,active)
                    rows.append(row)
    return {"scope":"actual_causal_widened_48k_binary32_input_boundary_open_detector",
            "base_rate":BASE,"factor":FACTOR,"tones_hz":TONES,"settle_samples":SETTLE,
            "window_samples":WINDOW,"tail_samples":TAIL,
            "input_sample_format":"nearest_binary32_widened_exactly","input_rounding_peak_v":float(np.max(abs(x-original))),
            "max_other_input_tone_v":max(leakage),
            "output_policies":MODES,"refit":False,"hosts":hosts,"observations":rows,
            "actual_detector_qualified":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--directory",type=Path,required=True)
    p.add_argument("--tl074",type=Path,required=True)
    a=p.parse_args()
    print(json.dumps(measure(a.directory,a.tl074),separators=(",",":"),allow_nan=False))
