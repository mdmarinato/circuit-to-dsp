"""Conditional fixed-gm equation check, not an SSI2140 device model.

Exact source resistors/capacitors interconnect four ideal isolated
transconductance cells at explicitly fixed datasheet gm. Ideal output
buffers have no load current effect; Q VCA output is forced zero.
"""
import argparse,json,sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_len_vcf4p_topology import measure as topology
from scripts.check_len_vcf4p_passive_cells import edges
from scripts.spice_decks import ac_responses

GMS=(160e-6,215e-6,270e-6)
C=1e-9
FREQS=(20,100,440,1000,2000,5000,10000,20000,40000,60000)
PROBES=("outc","outb","outa","outd")
INPUTS=("cellc","cellb","cella","celld")
UNKNOWNS=("divider","qinput",*INPUTS,*PROBES)
LIMIT=1e-8


def deck(gm,wrong=False):
    rows=[".netlist","Vdrive drive 0 AC 1"]
    for i,(a,b,r) in enumerate(edges()):rows.append(f"R{i} {a} {b} {r}")
    for i,(inp,out) in enumerate(zip(INPUTS,PROBES)):
        cap="cap"+out;value=2*C if wrong and i==1 else C
        rows.extend([f"Gm{i} {cap} 0 {inp} 0 {gm:.17g}",f"Cpole{i} {cap} 0 {value:.17g}",f"Ebuf{i} {out} 0 {cap} 0 1"])
    return "\n".join(rows+[".end",""])


def reference(gm,f):
    idx={n:i for i,n in enumerate(UNKNOWNS)};known={"0":0.,"drive":1.}
    g=np.zeros((len(idx),len(idx)),dtype=complex);rhs=np.zeros(len(idx),dtype=complex)
    # Resistive KCL of only the six input nodes. The ideal buffer imposes
    # its output voltage but does not load the integrating-capacitor node.
    for a,b,r in edges():
        for x,y in ((a,b),(b,a)):
            if x not in idx or x in PROBES:continue
            i=idx[x];g[i,i]+=1/r
            if y in idx:g[i,idx[y]]-=1/r
            else:rhs[i]+=known[y]/r
    for inp,out in zip(INPUTS,PROBES):
        i=idx[out];g[i,idx[inp]]=gm;g[i,i]=2j*np.pi*f*C
    v=np.linalg.solve(g,rhs)
    return v[[idx[p]for p in PROBES]]


def measure(directory):
    topology(directory)
    actual=ac_responses({str(i):deck(gm) for i,gm in enumerate(GMS)},FREQS,probes=PROBES);rows=[]
    for i,gm in enumerate(GMS):
        for f,obs in zip(FREQS,actual[str(i)]):
            want=reference(gm,f)
            for node,z,v in zip(PROBES,obs,want):
                error=float(abs(z-v));rows.append({"gm_S":gm,"frequency_hz":f,"node":node,
                      "actual_complex":[float(z.real),float(z.imag)],"independent_complex":[float(v.real),float(v.imag)],
                      "absolute_complex_error":error,"pass":error<=LIMIT})
    wrong=ac_responses({"wrong":deck(GMS[1],True)},(1000,),probes=PROBES)["wrong"][0]
    neg=float(max(abs(np.asarray(wrong)-reference(GMS[1],1000))))
    if neg<=LIMIT:raise ValueError("Wrong capacitor escaped comparator.")
    return {"scope":"conditional_fixed_datasheet_gm_ideal_buffer_four_cell_equation_diagnostic",
            "gm_values_S":GMS,"timing_cap_F":C,"fixed_gm_not_actual_device_measurement":True,
            "Q_VCA_output_forced_zero":True,"ideal_isolated_output_buffers":True,"limit":LIMIT,"rows":rows,
            "observations":len(rows),"passes":sum(v["pass"]for v in rows),
            "wrong_second_cell_capacitor_negative_max_difference":neg,
            "actual_SSI2140_model":False,"actual_cutoff_resonance_qualified":False,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True);a=p.parse_args()
    print(json.dumps(measure(a.directory),sort_keys=True,separators=(",",":"),allow_nan=False))
