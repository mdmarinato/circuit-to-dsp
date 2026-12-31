"""Independent actual AC comparison through the shipped scoped CSV runner."""
import argparse
import csv
import itertools
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.run_scoped_adder import run,INPUT_HEADER,BASE
from scripts.check_len_adder_boundary_discrete import BOUNDARIES
from scripts.check_len_adder_signal_reference import checked_source,model_bytes,TL072_SHA,TL074_SHA,deck,PROBES
from scripts.check_len_buff_mult_tl074 import translate_linear_poly
from scripts.check_len_mixer2_discrete import verdict
from scripts.spice_decks import ac_responses

TONES=((230,13210),(680,14630),(1090,17170),(1790,19730),(2770,8230),(4310,11330))
AMPS=(.03,.02)
PHASES=(.13,-.37)
SETTLE=2048
WINDOW=4800
TAIL=512


def stimulus():
    t=np.arange(SETTLE+WINDOW)/BASE
    x=np.column_stack([sum(a*np.sin(2*np.pi*f*t+p) for a,f,p in zip(AMPS,fs,PHASES)) for fs in TONES])
    return np.vstack((x,np.zeros((TAIL,6))))


def measure(directory,path72,path74):
    coverage=checked_source(directory)
    if coverage["observed_contact_count"]!=176:raise ValueError("Source ledger differs.")
    m72=translate_linear_poly(model_bytes(path72,TL072_SHA));m74=translate_linear_poly(model_bytes(path74,TL074_SHA))
    cases=list(itertools.product(BOUNDARIES,(12,15)))
    freq=sorted(f for fs in TONES for f in fs)
    actual=ac_responses({f"{i}-{d}":deck(m74,m72,(True,)*6,d+1,rail,source_ohm=b[0],loads=b[1:])
                         for i,(b,rail) in enumerate(cases) for d in range(6)},freq,probes=PROBES)
    x=stimulus();t=np.arange(SETTLE,SETTLE+WINDOW);w=np.exp(-2j*np.pi*np.outer(np.asarray(freq)/BASE,t))/WINDOW
    drive=w@x[SETTLE:SETTLE+WINDOW]
    rows=[];hosts=[]
    with TemporaryDirectory() as tmp:
        p=Path(tmp)/"input.csv"
        with p.open("w",newline="") as f:
            writer=csv.writer(f);writer.writerow(INPUT_HEADER);writer.writerows(x)
        for i,(b,rail) in enumerate(cases):
            out=Path(tmp)/f"out-{i}";r=run(rail,b,BASE,p,out)
            y=np.loadtxt(out/"output.csv",delimiter=",",skiprows=1)
            if y.shape!=(len(x),2):raise ValueError("Runner shape changed.")
            coeff=w@y[SETTLE:SETTLE+WINDOW]
            hosts.append({"rail_v":rail,"boundary":b,"input_sha256":r["input_sha256"],"output_sha256":r["output_sha256"],
                          "host_identity":r["host_identity"],"latency_samples":r["latency_samples"],
                          "tail64_v":float(np.max(abs(y[-64:]))),"peak_output_v":r["peak_output_v"]})
            for d,fs in enumerate(TONES):
                ref=np.asarray(actual[f"{i}-{d}"])
                for f in fs:
                    k=freq.index(f);a=drive[k,d]
                    if abs(a)<.009 or max(abs(drive[k,j]) for j in range(6) if j!=d)>1e-12:
                        raise ValueError("Independent input tone missing.")
                    for j,port in enumerate(("out1","out2")):
                        active=j==d//3
                        v=coeff[k,j]/a*np.exp(2j*np.pi*f*r["latency_samples"]/BASE)
                        rows.append({"rail_v":rail,"boundary":b,"driver":d,"port":port,"active":active,
                                     "hz":f,**verdict(v,ref[k,j],active)})
    return {"scope":"actual_scoped_csv_runner_independent_synthetic_multitone_translated_signal_only",
            "rate":BASE,"tones_hz":TONES,"amplitudes_v":AMPS,"phase_rad":PHASES,"settle_samples":SETTLE,
            "window_samples":WINDOW,"tail_samples":TAIL,"hosts":hosts,"observations":rows,
            "whole_circuit_DSP_qualified":False,"actual_vendor_model_qualified":False,"physical_fidelity":"not_run"}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    p.add_argument("--tl072",type=Path,required=True);p.add_argument("--tl074",type=Path,required=True)
    a=p.parse_args();print(json.dumps(measure(a.directory,a.tl072,a.tl074),separators=(",",":"),allow_nan=False))
