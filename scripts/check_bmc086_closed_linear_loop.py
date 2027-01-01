"""Close the visible resonance return only in the already bounded ideal AC model."""
import itertools
import json
import sys
from hashlib import sha256
from pathlib import Path

import numpy as np

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.spice_decks import ac_responses
from scripts.check_super_vcas_slider_cv import segment
from scripts.check_bmc086_linearized_stages import deck as stages,reference as open_stages,A

PRIOR="91eeb65304607860111c6c9026d4fede858aa6ed552720eb4f555df32bc27abf"
FRACTIONS=(0.,.5,.9,1.)
FREQS=(1,20,100,500,1000,5000,10000,20000)
LOAD=10000.
PROBES=("entry","wiper","raw","out")
LIMIT=1e-7


def deck(r,f,*,mutant=False):
    lines=[x for x in stages(r,LOAD).splitlines()if x not in (".end","")and not x.startswith("Ventry")]
    lines.extend(["Vinput input 0 AC 1","Rinput input minusin 470k",
                  segment("resupper","out"if mutant else"raw","wiper",100000*(1-f)),
                  segment("reslower","wiper","0",100000*f),"Rres wiper minusin 470k",
                  "Rfeedbackin entry minusin 100k","Cfeedbackin entry minusin 100p",
                  f"Eentry entry 0 0 minusin {A:.17g}"])
    return "\n".join(lines+[".end",""])


def reference(r,f,hz):
    # Raw readout drives the resonance pot BEFORE the 1k output resistor.
    h=open_stages(r,LOAD,hz)[-2]
    zi=470000.;thev=100000*f*(1-f);zr=470000+thev
    y=1/zi+1/zr+(1+A)*(1/100000+2j*np.pi*hz*100e-12)
    # Entry output first inversion, raw output second inversion: positive loop.
    den=1+A*h*f/(zr*y)
    entry=-A/(zi*y*den)
    raw=h*entry;inv=-entry/A
    wiper=(raw*f*470000+inv*thev)/zr
    return np.array([entry,wiper,raw,raw*LOAD/(1000+LOAD)]),den


def measure():
    raw=(ROOT/"database/source-revision-audits/bmc086-diode-columns-775.json").read_bytes()
    if sha256(raw).hexdigest()!=PRIOR:raise ValueError("Prior graph receipt differs")
    supported=[(i,r["segment_resistance_ohm"])for i,r in enumerate(json.loads(raw)["rows"])if r.get("pass_all")is True]
    if len(supported)!=22:raise ValueError("Prior denominator changed")
    config=list(itertools.product(supported,FRACTIONS))
    data=ac_responses({str(j):deck(r,f)for j,((i,r),f) in enumerate(config)},FREQS,probes=PROBES)
    rows=[]
    for j,((i,r),f) in enumerate(config):
        for hz,actual in zip(FREQS,data[str(j)]):
            want,den=reference(r,f,hz);error=float(max(abs(np.asarray(actual)-want)))
            rows.append({"prior_row_index":i,"imposed_incremental_resistance_ohm":r,"electrical_resonance_fraction":f,
                         "frequency_hz":hz,"actual":[[a.real,a.imag]for a in actual],
                         "expected":[[a.real,a.imag]for a in want],"abs_return_denominator":float(abs(den)),
                         "max_error":error,"pass":error<=LIMIT})
    r=supported[len(supported)//2][1]
    a=ac_responses({"mutant":deck(r,1.,mutant=True)},(1000,),probes=PROBES)["mutant"][0]
    error=float(max(abs(np.asarray(a)-reference(r,1.,1000)[0])))
    if error<=LIMIT:raise ValueError("Wrong post-output feedback pickoff escaped")
    return {"scope":"BMC086_visible_closed_resonance_loop_linearized_ideal_AC_only",
            "prior_graph_receipt_sha256":PRIOR,"prior_refused_bias_conditions_retained":50,
            "hypothetical_output_load_ohm":LOAD,"limit":LIMIT,"probes":PROBES,"rows":rows,
            "passes":sum(r["pass"]for r in rows),"minimum_sampled_abs_return_denominator":min(r["abs_return_denominator"]for r in rows),
            "wrong_post_output_feedback_pickoff_error":error,"actual_loop_stability_and_limit_cycle_qualified":False,
            "actual_fitted_diode_and_TL074_qualified":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}


if __name__=="__main__":
    print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
