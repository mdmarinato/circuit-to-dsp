"""Original direct-entry inverting sum and forced pre-output resonance divider."""
import argparse
import itertools
import json
import subprocess
import sys
from hashlib import sha256
from pathlib import Path

import numpy as np

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.spice_decks import ac_responses
from scripts.check_super_vcas_slider_cv import segment
from scripts import check_len_lfo_analog_threshold as worker

PRIOR="4f11506ba58650e5cc2d24495f6e225f37e411168e491d0b3d285033238e8fea"
FRACTIONS=(0.,.25,.5,1.)
DRIVES=((1.,0.),(0.,1.),(1.,-1.),(1.,1.))
SOURCES=(0.,1000.,10000.)
FREQS=(1,20,100,1000,5000,10000,20000,40000)
PROBES=("wiper","minus","raw")
A=1e8
LIMIT=1e-8


def lines(drive,f,rs,hz=None,*,mutant=False):
    out=[]
    for name,v in zip(("input","resraw"),drive):
        source=f"AC {abs(v)} {180 if v<0 else 0}"if hz is not None else f"DC {v}"
        out.append(f"V{name} {name} 0 {source}")
    out.extend([segment("input_source","input","jack",rs),"Rinput jack minus 470k",
                segment("potupper","resraw","wiper",100000*(1-f)),
                segment("potlower","wiper","0",100000*f),"Rres wiper minus 470k",
                "Rfeedback raw minus 100k","Eamp raw 0 0 minus 100meg"])
    if not mutant:out.append("Cfeedback raw minus 100p")
    return out


def reference(drive,f,rs,hz):
    # Loaded resonance divider Thevenin network, unlike a rheostat.
    zi=470000+rs
    thev=100000*f*(1-f);zr=470000+thev
    yfb=1/100000+2j*np.pi*hz*100e-12
    inv=(drive[0]/zi+drive[1]*f/zr)/(1/zi+1/zr+(1+A)*yfb)
    wiper=(drive[1]*f*470000+inv*thev)/zr
    return np.array([wiper,inv,-A*inv])


def acdeck(drive,f,rs,*,mutant=False):
    return "\n".join([".netlist",*lines(drive,f,rs,1,mutant=mutant),".end",""])


def run_dc(drive,f,rs):
    p=subprocess.run([sys.executable,"-m","scripts.check_bmc086_input_sum","--worker"],
                     input=json.dumps(["Direct entry DC boundary",*lines(drive,f,rs),".op",".end"]),
                     text=True,capture_output=True,cwd=ROOT,check=True,timeout=30)
    return json.loads(p.stdout)["values"]


def measure():
    if sha256((ROOT/"database/source-revision-audits/bmc086-intake-772.json").read_bytes()).hexdigest()!=PRIOR:
        raise ValueError("Original review differs")
    conditions=list(itertools.product(DRIVES,FRACTIONS,SOURCES))
    ac=ac_responses({str(i):acdeck(*c)for i,c in enumerate(conditions)},FREQS,probes=PROBES)
    rows=[]
    for i,(drive,f,rs)in enumerate(conditions):
        for hz,actual in zip(FREQS,ac[str(i)]):
            want=reference(drive,f,rs,hz);err=float(max(abs(np.asarray(actual)-want)))
            rows.append({"drive":drive,"resonance_electrical_fraction":f,"input_source_ohm":rs,
                         "frequency_hz":hz,"actual":[[a.real,a.imag]for a in actual],
                         "expected":[[a.real,a.imag]for a in want],"max_error":err,"pass":err<=LIMIT})
    dc=[]
    for drive,f in itertools.product(((1.,0.),(-1.,0.),(0.,1.)),FRACTIONS):
        actual=run_dc(drive,f,0.);want=reference(drive,f,0.,0.).real;err=float(max(abs(np.asarray(actual)-want)))
        dc.append({"drive":drive,"resonance_electrical_fraction":f,"actual":actual,
                   "expected":want.tolist(),"max_error":err,"pass":err<=LIMIT})
    m=ac_responses({"missing":acdeck(DRIVES[0],.5,0.,mutant=True)},(20000,),probes=PROBES)["missing"][0]
    error=float(max(abs(np.asarray(m)-reference(DRIVES[0],.5,0.,20000))))
    if error<=LIMIT:raise ValueError("Missing feedback capacitor escaped")
    return {"scope":"BMC086_original_entry_and_forced_resonance_sum_finite_ideal",
            "source_sha256":PRIOR,"limit":LIMIT,"rows":rows,"passes":sum(r["pass"]for r in rows),
            "dc_rows":dc,"dc_passes":sum(r["pass"]for r in dc),
            "entry_1V_dc_ideal_output_v":float(reference((1.,0.),0.,0.,0.)[-1].real),
            "missing_feedback_cap_mutant_error":error,"actual_C100K_taper_qualified":False,
            "actual_TL074_and_closed_resonance_loop_qualified":False,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--worker",action="store_true")
    if p.parse_args().worker:
        worker.PROBES=PROBES;print(json.dumps(worker.worker(json.load(sys.stdin)),allow_nan=False))
    else:print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
