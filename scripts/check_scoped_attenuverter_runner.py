"""New independent multitone actual CSV runner comparison for fixed signal profiles."""
import argparse
import csv
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_scoped_attenuverter_portability import source_bank,profile_key,BASE,FACTOR
from scripts.check_len_attenuverter_host import source_review,audit,model_bytes,TL074_SHA,translate_linear_poly,vendor_deck,ac_responses,LIMITS,IDLE_LIMIT
from scripts.check_scoped_attenuverter_simultaneous import verdict
from scripts.run_scoped_attenuverter import run,INPUT_HEADER

TONES=((420,19830),(1780,14970))
AMPS=(.025,.015)
PHASES=(-.29,.47)
SETTLE=4096
WINDOW=4800
TAIL=512

def stimulus():
    t=np.arange(SETTLE+WINDOW)/BASE
    x=np.column_stack([sum(a*np.sin(2*np.pi*f*t+p) for a,f,p in zip(AMPS,fs,PHASES)) for fs in TONES])
    return np.vstack((x,np.zeros((TAIL,2))))

def measure(directory,model_path):
    bank=source_bank();audit(source_review(directory)["ledger"])
    model=translate_linear_poly(model_bytes(model_path,TL074_SHA));freq=sorted(f for fs in TONES for f in fs)
    profiles=bank["profiles"]
    ref=ac_responses({f"{i}-{d}":vendor_deck(model,tuple(v["mask"]),tuple(v["gain_fraction"]),d,v["rail_v"])
        for i,v in enumerate(profiles) for d in (1,2)},freq,probes=("out1","out2"))
    x=stimulus();t=np.arange(SETTLE,SETTLE+WINDOW);w=np.exp(-2j*np.pi*np.outer(np.asarray(freq)/BASE,t))/WINDOW
    drive=w@x[SETTLE:SETTLE+WINDOW];rows=[];hosts=[]
    with TemporaryDirectory() as tmp:
        p=Path(tmp)/"input.csv"
        with p.open("w",newline="") as f:
            writer=csv.writer(f);writer.writerow(INPUT_HEADER);writer.writerows(x)
        for i,v in enumerate(profiles):
            rail,mask,frac=profile_key(v);out=Path(tmp)/f"result-{i}"
            report=run(rail,mask,frac,BASE,p,out)
            y=np.loadtxt(out/"output.csv",delimiter=",",skiprows=1)
            if y.shape!=(len(x),2) or report["latency_samples"]!=64:raise ValueError("Actual runner output shape/latency differs.")
            hosts.append({"rail_v":rail,"mask":mask,"gain_fraction":frac,"host_identity":report["host_identity"],
                          "input_sha256":report["input_sha256"],"output_sha256":report["output_sha256"],
                          "latency_samples":report["latency_samples"],"tail64_v":float(np.max(abs(y[-64:])))})
            coeff=w@y[SETTLE:SETTLE+WINDOW]
            for d,fs in enumerate(TONES):
                target=np.asarray(ref[f"{i}-{d+1}"])
                for hz in fs:
                    k=freq.index(hz);a=drive[k,d]
                    if abs(a)<.007 or abs(drive[k,1-d])>1e-12:raise ValueError("Independent tone missing.")
                    for j in range(2):
                        u1=mask[0] and d==0;u2=(d==1) if mask[1] else u1
                        active=bool(u1 if j==0 else u2 or (u1 and not mask[2]))
                        actual=coeff[k,j]/a*np.exp(2j*np.pi*hz*64/BASE)
                        rows.append({"rail_v":rail,"mask":mask,"gain_fraction":frac,"driver":d+1,"output":j+1,
                                     "hz":hz,"active":active,**verdict(actual,target[k,j],active)})
    return {"scope":"actual_scoped_attenuverter_csv_runner_independent_translated_signal_only",
            "base_rate":BASE,"factor":FACTOR,"latency_samples":64,"tones_hz":TONES,"amplitudes_v":AMPS,
            "phase_rad":PHASES,"settle_samples":SETTLE,"window_samples":WINDOW,"tail_samples":TAIL,
            "limits_db_deg":LIMITS,"idle_limit_v_per_unit":IDLE_LIMIT,"hosts":hosts,"observations":rows,
            "whole_circuit_DSP_qualified":False,"actual_reference_qualified":False,"physical_fidelity":"not_run"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    p.add_argument("--tl074",type=Path,required=True);a=p.parse_args()
    print(json.dumps(measure(a.directory,a.tl074),sort_keys=True,separators=(",",":"),allow_nan=False))
