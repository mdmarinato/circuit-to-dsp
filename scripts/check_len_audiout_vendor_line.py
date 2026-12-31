"""Finite translated TI TL072/TL074 stereo signal AC, ideal headphone boundary.

The LM4808 remains an explicitly ideal feedback branch only; no substitute
electrical macro or actual headphone output result is asserted.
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
from scripts.check_len_audiout_ideal import deck,expected,source_review,FREQS,MASKS,FRACTIONS,LOADS,PROBES
from scripts.check_len_adder_signal_reference import model_bytes,TL072_SHA,TL074_SHA
from scripts.check_len_buff_mult_tl074 import translate_linear_poly
from scripts.spice_decks import ac_deck,ac_responses

LIMITS=(.001,.05)
IDLE_LIMIT=1e-8
LINE_PROBES=PROBES[:12]


def vendor_deck(m72,m74,mask,q,driver,load,rail):
    if rail not in (12,15):raise ValueError("Require fixed diagnostic rail.")
    d=deck(mask,q,driver,load).replace("VP vplus 0 12",f"VP vplus 0 {rail}").replace("VM vminus 0 -12",f"VM vminus 0 {-rail}")
    for s in ("l","r"):
        for old,new in ((f"EPRE{s} pre{s} 0 0 sum{s} 1e8",f"XPRE{s} 0 sum{s} vplus vminus pre{s} TL072"),
                        (f"EPOS{s} posraw{s} 0 0 lsum{s} 1e8",f"XPOS{s} 0 lsum{s} vplus vminus posraw{s} TL074"),
                        (f"ENEG{s} negraw{s} 0 nplus{s} nsum{s} 1e8",f"XNEG{s} nplus{s} nsum{s} vplus vminus negraw{s} TL074")):
            if d.count(old)!=1:raise ValueError("Ideal amplifier seam differs.")
            d=d.replace(old,new)
    # Original independently ideal headphone boundary retained exactly.
    return d[:-5]+m72.strip()+"\n"+m74.strip()+"\n.end\n"


def original_attempt(m72,m74):
    d=vendor_deck(m72,m74,(True,True),FRACTIONS[0],0,LOADS[0],12)
    try:
        q=subprocess.run([sys.executable,"-m","scripts.check_len_bus_driver_vendor","--original-worker"],cwd=ROOT,
                         input=json.dumps(ac_deck(d).strip().splitlines()),text=True,capture_output=True,timeout=30,check=True)
        return json.loads(q.stdout)
    except (subprocess.SubprocessError,ValueError):
        return {"status":"refused","reason":"Isolated original diagnostic worker failed."}


def measure(directory,path72,path74):
    if source_review(directory)["coverage"]["observed_contact_count"]!=199:raise ValueError("Original source ledger differs.")
    raw72=model_bytes(path72,TL072_SHA);raw74=model_bytes(path74,TL074_SHA)
    original=original_attempt(raw72,raw74)
    m72=translate_linear_poly(raw72);m74=translate_linear_poly(raw74)
    cases=list(itertools.product(MASKS,FRACTIONS,range(2),LOADS,(12,15)))
    actual=ac_responses({str(i):vendor_deck(m72,m74,*args) for i,args in enumerate(cases)},FREQS,probes=LINE_PROBES)
    rows=[]
    for i,(mask,q,driver,load,rail) in enumerate(cases):
        obs=np.asarray(actual[str(i)]);target=expected(mask,q,driver,load)[:,:len(LINE_PROBES)]
        for j,port in enumerate(LINE_PROBES):
            ref=target[:,j];v=obs[:,j]
            active=bool(np.max(abs(ref))>IDLE_LIMIT)
            row={"jack_patched":mask,"pot_resistance_fractions":q,"driver":driver,"loads_ohm":load,
                 "rail_v":rail,"port":port,"active":active}
            if active and np.min(abs(v))>1e-15:
                ratio=v/ref;g=float(np.max(abs(20*np.log10(abs(ratio)))));ph=float(np.max(abs(np.angle(ratio,deg=True))))
                row.update(max_gain_error_db=g,max_phase_error_deg=ph,matches_ideal=g<=LIMITS[0] and ph<=LIMITS[1])
            elif not active:
                idle=float(np.max(abs(v)));row.update(max_idle_v=idle,matches_ideal=idle<=IDLE_LIMIT)
            else:row.update(matches_ideal=False,reason="Near-zero actual active response.")
            rows.append(row)
    return {"scope":"translated_tl072_tl074_line_signal_with_explicit_ideal_lm4808_boundary_only",
            "TL072_SHA":TL072_SHA,"TL074_SHA":TL074_SHA,"original_attempt":original,
            "frequency_hz":FREQS,"probes":LINE_PROBES,"basis_cases":len(cases),
            "AC_probe_observations":len(cases)*len(FREQS)*len(LINE_PROBES),"limits_db_deg":LIMITS,"idle_limit_v":IDLE_LIMIT,
            "results":rows,"actual_vendor_models_qualified":False,"actual_lm4808_qualified":False,
            "actual_headphone_drive_qualified":False,"actual_power_qualified":False,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    p.add_argument("--tl072",type=Path,required=True);p.add_argument("--tl074",type=Path,required=True)
    a=p.parse_args();print(json.dumps(measure(a.directory,a.tl072,a.tl074),separators=(",",":"),allow_nan=False))
