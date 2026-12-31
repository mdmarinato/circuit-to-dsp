"""Separate differential/common-mode finite line output with explicit loads."""
import argparse
import itertools
import json
from pathlib import Path
import sys
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_len_audiout_vendor_line import vendor_deck,model_bytes,TL072_SHA,TL074_SHA,translate_linear_poly,source_review
from scripts.check_len_audiout_ideal import deck,FRACTIONS,LOADS
from scripts.spice_decks import ac_responses

FREQS=(37,300,1150,3900,8200,14500,19750)
# Differential load followed by positive and negative terminal shunts.
FIXTURES=((600,100000,100000),(10000,100000,100000),(47000,100000,100000),(10000,10000,100000))
PROBES=("lpos","lneg","rpos","rneg")


def loaded(deck_text,fixture):
    if fixture not in FIXTURES:raise ValueError("Explicit load fixture required.")
    d,p,n=fixture
    for side in ("l","r"):
        for old,new in ((f"RDIFF{side} {side}pos {side}neg {LOADS[0][1]}",f"RDIFF{side} {side}pos {side}neg {d}"),
                        (f"RCP{side} {side}pos 0 100000",f"RCP{side} {side}pos 0 {p}"),
                        (f"RCN{side} {side}neg 0 100000",f"RCN{side} {side}neg 0 {n}")):
            if deck_text.count(old)!=1:raise ValueError("External fixture seam differs.")
            deck_text=deck_text.replace(old,new)
    return deck_text


def spectral_metrics(value,ref):
    diff=value[0]-value[1];common=(value[0]+value[1])/2
    dref=ref[0]-ref[1];cref=(ref[0]+ref[1])/2
    if abs(dref)<1e-12:return {"idle_diff_v":float(abs(diff)),"idle_common_v":float(abs(common))}
    ratio=diff/dref
    return {"differential_gain_error_db":float(abs(20*np.log10(abs(ratio)))),
            "differential_phase_error_deg":float(abs(np.angle(ratio,deg=True))),
            "common_v":float(abs(common)),"ideal_common_v":float(abs(cref)),
            "common_difference_v":float(abs(common-cref)),
            "common_to_differential_db":float(20*np.log10(abs(common/diff))) if abs(common)>1e-30 else None}


def measure(directory,path72,path74):
    if source_review(directory)["coverage"]["observed_contact_count"]!=199:raise ValueError("Original source ledger differs.")
    m72=translate_linear_poly(model_bytes(path72,TL072_SHA));m74=translate_linear_poly(model_bytes(path74,TL074_SHA))
    cases=list(itertools.product(FRACTIONS,range(2),(12,15),FIXTURES))
    decks={}
    for i,(q,driver,rail,fixture) in enumerate(cases):
        args=((True,True),q,driver,LOADS[0])
        decks[f"{i}-ideal"]=loaded(deck(*args),fixture)
        decks[f"{i}-finite"]=loaded(vendor_deck(m72,m74,*args,rail),fixture)
    actual=ac_responses(decks,FREQS,probes=PROBES);rows=[]
    for i,(q,driver,rail,fixture) in enumerate(cases):
        a=np.asarray(actual[f"{i}-ideal"]);b=np.asarray(actual[f"{i}-finite"])
        for j,side in enumerate(("left","right")):
            for k,hz in enumerate(FREQS):
                row={"pot_resistance_fractions":q,"driver":driver,"rail_v":rail,"load_fixture_ohm":fixture,
                     "side":side,"active":driver==j,"frequency_hz":hz}
                row.update(spectral_metrics(b[k,2*j:2*j+2],a[k,2*j:2*j+2]));rows.append(row)
    return {"scope":"separate_balanced_differential_common_mode_translated_line_under_explicit_external_loads_only",
            "frequency_hz":FREQS,"fixtures_ohm":FIXTURES,"headphone_boundary_load_ohm":LOADS[0][0],
            "basis_cases_per_variant":len(cases),"AC_probe_observations_per_variant":len(cases)*len(FREQS)*len(PROBES),
            "rows":rows,"actual_lm4808_qualified":False,"actual_power_qualified":False,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    p.add_argument("--tl072",type=Path,required=True);p.add_argument("--tl074",type=Path,required=True)
    a=p.parse_args();print(json.dumps(measure(a.directory,a.tl072,a.tl074),separators=(",",":"),allow_nan=False))
