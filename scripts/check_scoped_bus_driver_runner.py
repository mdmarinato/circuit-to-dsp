"""Independent actual file runner six-observation Bus Driver signal holdout."""
import argparse
import csv
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_scoped_bus_driver_portability import source_bank,key,BASE,FACTOR
from scripts.check_len_bus_driver_host import source_review,audit,model_bytes,TL074_SHA,translate_linear_poly,vendor_deck,ac_responses,OUT_PROBES,LIMITS,IDLE_LIMIT,status,alias_check
from scripts.run_scoped_bus_driver import run,INPUT_HEADER
TONES=((830,18370),(2390,15730))
AMPS=(.025,.015)
PHASES=(-.37,.13)
SETTLE=4096
WINDOW=4800
TAIL=512
def stimulus():
    t=np.arange(SETTLE+WINDOW)/BASE
    x=np.column_stack([sum(a*np.sin(2*np.pi*f*t+p) for a,f,p in zip(AMPS,fs,PHASES)) for fs in TONES])
    return np.vstack((x,np.zeros((TAIL,2))))
def measure(directory,model_path):
    bank=source_bank();audit(source_review(directory)["ledger"])
    model=translate_linear_poly(model_bytes(model_path,TL074_SHA));freq=sorted(f for fs in TONES for f in fs);profiles=bank["profiles"]
    refs=ac_responses({f"{i}-{d}":vendor_deck(model,tuple(v["jack_patched"]),v["switch_closed"],d,v["source_ohm"],v["rail_v"])
          for i,v in enumerate(profiles) for d in (0,1)},freq,probes=OUT_PROBES)
    x=stimulus();t=np.arange(SETTLE,SETTLE+WINDOW);w=np.exp(-2j*np.pi*np.outer(np.asarray(freq)/BASE,t))/WINDOW
    drive=w@x[SETTLE:SETTLE+WINDOW];hosts=[];rows=[]
    with TemporaryDirectory() as tmp:
        p=Path(tmp)/"input.csv"
        with p.open("w",newline="") as f:
            writer=csv.writer(f);writer.writerow(INPUT_HEADER);writer.writerows(x)
        for i,v in enumerate(profiles):
            rail,mask,closed,rs=key(v);out=Path(tmp)/f"out-{i}"
            report=run(rail,mask,closed,rs,BASE,p,out)
            y=np.loadtxt(out/"output.csv",delimiter=",",skiprows=1)
            if y.shape!=(len(x),6) or not alias_check(y,closed) or report["latency_samples"]!=64:
                raise ValueError("Actual file runner signal relations differ.")
            common={"rail_v":rail,"jack_patched":mask,"switch_closed":closed,"source_ohm":rs}
            hosts.append({**common,"host_identity":report["host_identity"],"input_sha256":report["input_sha256"],
                "output_sha256":report["output_sha256"],"latency_samples":report["latency_samples"],"tail64_v":float(np.max(abs(y[-64:])))})
            coeff=w@y[SETTLE:SETTLE+WINDOW]
            for d,fs in enumerate(TONES):
                ref=np.asarray(refs[f"{i}-{d}"])
                for hz in fs:
                    k=freq.index(hz);a=drive[k,d]
                    if abs(a)<.007 or abs(drive[k,1-d])>1e-12:raise ValueError("Independent tone missing.")
                    for j,port in enumerate(OUT_PROBES):
                        active=bool(mask[d] and ((j<4 and j//2==d) or (j>=4 and closed and j-4==d)))
                        value=coeff[k,j]/a*np.exp(2j*np.pi*hz*64/BASE)
                        rows.append({**common,"driver":d,"port":port,"hz":hz,"active":active,**status(value,ref[k,j],active)})
    return {"scope":"actual_bounded_bus_driver_csv_runner_translated_signal_only","base_rate":BASE,"factor":FACTOR,
            "latency_samples":64,"ports":OUT_PROBES,"tones_hz":TONES,"amplitudes_v":AMPS,"phase_rad":PHASES,
            "settle_samples":SETTLE,"window_samples":WINDOW,"tail_samples":TAIL,"limits_db_deg":LIMITS,"idle_limit_v":IDLE_LIMIT,
            "hosts":hosts,"observations":rows,"whole_circuit_DSP_qualified":False,"actual_power_qualified":False,
            "actual_vendor_model_qualified":False,"bus_interaction_qualified":False,"physical_fidelity":"not_run"}
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    p.add_argument("--tl074",type=Path,required=True);a=p.parse_args()
    print(json.dumps(measure(a.directory,a.tl074),sort_keys=True,separators=(",",":"),allow_nan=False))
