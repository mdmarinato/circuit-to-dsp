"""Finite translated TL074 signal diagnostic, explicit open-detector scope."""
import argparse
import itertools
import json
from pathlib import Path
import subprocess
import sys
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_len_mixer2_ideal import deck,expected,source_review,ac_responses,PATTERNS,FRACTIONS,FREQS,PROBES
from scripts.check_len_adder_signal_reference import model_bytes,TL074_SHA
from scripts.check_len_buff_mult_tl074 import translate_linear_poly
from scripts.spice_decks import ac_deck

LIMITS=(.001,.05)
IDLE_LIMIT=1e-8
AMPLIFIERS={f"E{stage}{k} {out}{k} 0 0 {sense}{k} 1e8":f"X{stage}{k} 0 {sense}{k} vplus vminus {out}{k} TL074"
            for k in (1,2) for stage,out,sense in (("A","gain","s"),("B","raw","t"))}


def vendor_deck(model,mask,patched,q,driver,rail):
    if rail not in (12,15):raise ValueError("Require exact fixed diagnostic rails.")
    d=deck(mask,patched,q,driver)
    for old,new in AMPLIFIERS.items():
        if d.count(old)!=1:raise ValueError("Original ideal amplifier seam differs.")
        d=d.replace(old,new)
    d=d.replace(".netlist\n",f".netlist\nVP vplus 0 {rail}\nVN vminus 0 {-rail}\n",1)
    return d[:-5]+model.strip()+"\n.end\n"


def original_attempt(model):
    d=vendor_deck(model,(True,)*6,False,FRACTIONS[0],0,15)
    try:
        q=subprocess.run([sys.executable,"-m","scripts.check_len_bus_driver_vendor","--original-worker"],cwd=ROOT,
                         input=json.dumps(ac_deck(d).strip().splitlines()),text=True,capture_output=True,timeout=30,check=True)
        r=json.loads(q.stdout)
    except (ValueError,subprocess.SubprocessError):return {"status":"refused","reason":"isolated original diagnostic worker failed"}
    return r


def measure(directory,model_path):
    if source_review(directory)["coverage"]["observed_contact_count"]!=226:raise ValueError("Source ledger differs.")
    raw=model_bytes(model_path,TL074_SHA);original=original_attempt(raw);model=translate_linear_poly(raw)
    cases=list(itertools.product((12,15),PATTERNS,(False,True),FRACTIONS,range(6)))
    actual=ac_responses({str(i):vendor_deck(model,mask,patched,q,drv,rail)
                         for i,(rail,mask,patched,q,drv) in enumerate(cases)},FREQS,probes=PROBES)
    rows=[]
    for i,(rail,mask,patched,q,driver) in enumerate(cases):
        obs=np.asarray(actual[str(i)]);target=expected(mask,patched,q,driver)
        common={"rail_v":rail,"jack_patched":mask,"output1_patched":patched,"pot_resistance_fractions":q,"driver":driver}
        for j,port in enumerate(PROBES):
            ref=target[:,j];v=obs[:,j];active=bool(np.max(abs(ref))>IDLE_LIMIT)
            row={**common,"port":port,"active":active}
            if active and np.min(abs(v))>1e-15:
                ratio=v/ref;g=float(np.max(abs(20*np.log10(abs(ratio)))));ph=float(np.max(abs(np.angle(ratio,deg=True))))
                row.update(max_gain_error_db=g,max_phase_error_deg=ph,matches_ideal=g<=LIMITS[0] and ph<=LIMITS[1])
            elif not active:
                idle=float(np.max(abs(v)));row.update(max_idle_v=idle,matches_ideal=idle<=IDLE_LIMIT)
            else:row.update(matches_ideal=False,reason="Near-zero actual active response.")
            rows.append(row)
    return {"scope":"translated_TL074_mixer2_open_detector_signal_AC_only","TL074_SHA":TL074_SHA,
            "original_attempt":original,"actual_vendor_model_qualified":False,"frequency_hz":FREQS,
            "input_masks":PATTERNS,"pot_resistance_fractions":FRACTIONS,"basis_cases":len(cases),
            "AC_probe_observations":len(cases)*len(FREQS)*len(PROBES),"gain_phase_limits":LIMITS,"idle_limit_v":IDLE_LIMIT,
            "results":rows,"actual_detector_qualified":False,"actual_power_qualified":False,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    p.add_argument("--tl074",type=Path,required=True);a=p.parse_args()
    print(json.dumps(measure(a.directory,a.tl074),separators=(",",":"),allow_nan=False))
