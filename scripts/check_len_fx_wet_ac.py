"""Conditional wet AC source impedance response: exact source, unsolved ABE module."""
import argparse,itertools,json,sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_len_fx_topology import measure as topology
from scripts.check_len_fx_wet_dc import deck as dc_deck,LOAD
from scripts.check_len_adder_signal_reference import model_bytes,TL074_SHA
from scripts.check_len_buff_mult_tl074 import translate_linear_poly
from scripts.spice_decks import ac_responses
RS=(10,100,1000,10000)
DRIVES=((.01,0.),(0.,.01),(.01,-.01),(.01,.01))
FREQS=(20,100,440,1000,5000,10000,20000,40000,60000)
DB_LIMIT=.1
PHASE_LIMIT=2.
ZERO_LIMIT=1e-6

def deck(model,r,vp,vm):
    rows=dc_deck(model,r,0.,0.)
    rows[0]=".netlist"
    for index,val in ((1,vp),(2,vm)):
        rows[index]=rows[index].split(" 0 ")[0]+f" 0 DC 0 AC {abs(val):.17g} {180 if val<0 else 0}"
    return "\n".join(rows[:-2]+[".end",""])

def reference(r,vp,vm,f,wrong=False):
    if r<=0:raise ValueError("Ideal forced port DC boundary refused")
    # Unknown portplus, ampplus, portminus, ampminus, wet; nodal rows
    # for four nodes plus the independent ideal virtual-short constraint.
    g=np.zeros((5,5),dtype=complex);rhs=np.zeros(5,dtype=complex);s=2j*np.pi*f
    def add(i,j,y):
        g[i,i]+=y
        if j is not None:g[i,j]-=y
    def branch(i,j,y):
        add(i,j,y);add(j,i,y)
    g[0,0]+=1/r;rhs[0]+=vp/r;g[2,2]+=1/r;rhs[2]+=vm/r
    add(0, None,1/2200);branch(0,1,1/10000);add(1,None,s*470e-12)
    branch(2,3,1/10000)
    # KCL at portminus and ampminus: wet is ideal driven, no KCL row.
    add(2,4,1/2200)if not wrong else add(3,4,1/2200)
    add(3,4,s*470e-12)
    g[4,1]=1;g[4,3]=-1
    sol=np.linalg.solve(g,rhs)
    return sol[4]

def measure(directory,model_path):
    t=topology(directory)
    if t["direct_resistive_DC_feedback_if_external_minus_is_ideal_forced_source"]:raise ValueError("Original topology differs")
    orig=model_bytes(model_path,TL074_SHA);model=translate_linear_poly(orig)
    cases=list(itertools.product(RS,DRIVES));results=ac_responses({str(i):deck(model,r,*v)for i,(r,v)in enumerate(cases)},FREQS,probes=("wet",));rows=[]
    for i,(r,drive)in enumerate(cases):
        for f,obs in zip(FREQS,results[str(i)]):
            z=obs[0];w=reference(r,*drive,f)
            row={"conditional_source_resistance_ohm":r,"forced_AC_port_voltages_V":drive,"frequency_hz":f,
                   "actual_complex":[z.real,z.imag],"ideal_complex":[float(w.real),float(w.imag)]}
            if abs(w)<1e-9:
                e=float(abs(z));row.update(zero_target=True,absolute_error_V=e,**{"pass":e<=ZERO_LIMIT})
            else:
                ratio=z/w;db=float(abs(20*np.log10(abs(ratio))));deg=float(abs(np.angle(ratio,deg=True)))
                row.update(zero_target=False,error_db=db,error_deg=deg,**{"pass":db<=DB_LIMIT and deg<=PHASE_LIMIT})
            rows.append(row)
    wrong=abs(reference(100,.01,-.01,1000,True)-reference(100,.01,-.01,1000))
    if wrong<.001:raise ValueError("Invented wet resistor path mutation escaped independent reference")
    return {"scope":"actual_translated_TL074_conditional_wet_AC_port_resistance_sensitivity","model_sha256":TL074_SHA,
            "ideal_forced_zero_ohm_port_refused_before_AC_due_to_DC_feedback_boundary":True,
            "diagnostic_port_resistances_ohm":RS,"gain_limit_db":DB_LIMIT,"phase_limit_deg":PHASE_LIMIT,"zero_limit_V":ZERO_LIMIT,
            "rows":rows,"observations":len(rows),"passes":sum(r["pass"]for r in rows),"invented_direct_feedback_model_difference_V":float(wrong),
            "actual_ABE_output_impedance_verified":False,"actual_DSP_effect_qualified":False,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True);p.add_argument("--tl074",type=Path,required=True);a=p.parse_args()
    print(json.dumps(measure(a.directory,a.tl074),sort_keys=True,separators=(",",":"),allow_nan=False))
