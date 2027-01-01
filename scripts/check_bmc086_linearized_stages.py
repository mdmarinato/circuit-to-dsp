"""Four buffered HP stages, 32 imposed incremental diode resistances, forced bias rails."""
import itertools
import json
import sys
from hashlib import sha256
from pathlib import Path

import numpy as np

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.spice_decks import ac_responses

PRIOR="91eeb65304607860111c6c9026d4fede858aa6ed552720eb4f555df32bc27abf"
LOADS=(10000.,100000.)
FREQS=(1,20,100,500,1000,5000,10000,20000)
A=1e8
LIMIT=1e-7
PROBES=tuple(f"tap{i}"for i in range(4))+tuple(f"buf{i}"for i in range(4))+("raw","out")


def deck(r,load,*,mutant=False):
    lines=[".netlist","Ventry entry 0 AC 1"]
    for c in range(4):
        path=["0",f"c{c}1",f"c{c}2",f"c{c}3",f"tap{c}",f"c{c}5",f"c{c}6",f"c{c}7","0"]
        for j,(a,b) in enumerate(zip(path,path[1:]),1):
            lines.append(f"R{c}{j} {a} {b} {r:.17g}")
        previous="entry"if c==0 else f"buf{c-1}"
        lines.extend([f"Cstage{c} {previous} tap{c} "+(".47u"if mutant and c==3 else".047u"),
                      f"Ebuf{c} buf{c} 0 tap{c} buf{c} {A:.17g}"])
    return "\n".join(lines+["Cout buf3 cout 10u","Rin cout minus 100k","Rfeedback raw minus 470k",
                             f"Eout raw 0 0 minus {A:.17g}","Rout raw out 1k",f"Rload out 0 {load:.17g}",".end",""])


def reference(r,load,hz):
    # Each midpoint sees two four-resistor strings in parallel, 2*r;
    # SPICE keeps every separate diode position.
    w=2j*np.pi*hz
    resistance=2*r
    h=w*.047e-6*resistance/(1+w*.047e-6*resistance)
    g=A/(1+A)
    previous=1.;taps=[];buffers=[]
    for _ in range(4):
        tap=previous*h;previous=tap*g
        taps.append(tap);buffers.append(previous)
    zin=100000+1/(w*10e-6)
    raw=-A*470000*previous/(470000+(1+A)*zin)
    return np.array(taps+buffers+[raw,raw*load/(1000+load)])


def measure():
    raw=(ROOT/"database/source-revision-audits/bmc086-diode-columns-775.json").read_bytes()
    if sha256(raw).hexdigest()!=PRIOR:raise ValueError("Exact forward-boundary receipt differs")
    previous=json.loads(raw)
    supported=[(i,r["segment_resistance_ohm"])for i,r in enumerate(previous["rows"])if r.get("pass_all")is True]
    if len(supported)!=22:raise ValueError("Prior denominator differs")
    configs=list(itertools.product(supported,LOADS))
    data=ac_responses({str(j):deck(r,load)for j,((i,r),load) in enumerate(configs)},FREQS,probes=PROBES)
    rows=[]
    for j,((index,r),load) in enumerate(configs):
        for hz,actual in zip(FREQS,data[str(j)]):
            want=reference(r,load,hz);error=float(max(abs(np.asarray(actual)-want)))
            rows.append({"prior_row_index":index,"imposed_incremental_resistance_ohm":r,"hypothetical_output_load_ohm":load,
                         "frequency_hz":hz,"actual":[[a.real,a.imag]for a in actual],
                         "expected":[[a.real,a.imag]for a in want],"max_error":error,"pass":error<=LIMIT})
    r=supported[len(supported)//2][1]
    a=ac_responses({"mutant":deck(r,10000.,mutant=True)},(1000,),probes=PROBES)["mutant"][0]
    error=float(max(abs(np.asarray(a)-reference(r,10000.,1000))))
    if error<=LIMIT:raise ValueError("Wrong fourth-stage capacitor escaped")
    return {"scope":"BMC086_all_four_buffered_series_HP_stages_with_selected_conditional_incremental_resistances_and_ideal_readout",
            "prior_graph_receipt_sha256":PRIOR,"prior_supported_conditions":len(supported),
            "prior_refused_conditions_retained":len(previous["rows"])-len(supported),
            "limit":LIMIT,"probes":PROBES,"rows":rows,"passes":sum(r["pass"]for r in rows),
            "wrong_fourth_cap_mutant_error":error,"actual_fitted_diode_incremental_resistance_qualified":False,
            "actual_TL074_buffer_and_closed_loop_qualified":False,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}


if __name__=="__main__":
    print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
