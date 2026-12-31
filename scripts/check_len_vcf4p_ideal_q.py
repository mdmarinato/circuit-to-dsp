"""Conditional manufacturer-law Q feedback calculation, not chip/hardware model."""
import argparse,json,sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_len_vcf4p_topology import measure as topology
from scripts.check_len_vcf4p_passive_cells import edges
from scripts.check_len_vcf4p_ideal_gm import deck as zero_q_deck,GMS,C,FREQS,INPUTS,PROBES,UNKNOWNS,LIMIT
from scripts.spice_decks import ac_responses
Q_CURRENTS=(0.,50e-6,100e-6,200e-6,222e-6,250e-6,300e-6,500e-6)
Q_GAIN_S_PER_A=30.
INTERNAL_ATTEN=1/17


def deck(gm,iq,wrong=False):
    value=iq*Q_GAIN_S_PER_A
    s=zero_q_deck(gm)
    a=f"GQ 0 cellc qinput 0 {value:.17g}"
    b=f"GFB {'0 cellc' if wrong else 'cellc 0'} outd 0 {value*INTERNAL_ATTEN:.17g}"
    return s.replace(".end\n",a+"\n"+b+"\n.end\n")


def state(gm,iq):
    """Eliminate six algebraic resistor nodes to obtain ideal capacitor state."""
    i={n:j for j,n in enumerate(UNKNOWNS[:6])};o={n:j for j,n in enumerate(PROBES)}
    g=np.zeros((6,6));b=np.zeros((6,4));w=np.zeros(6)
    for a,z,r in edges():
        for x,y in ((a,z),(z,a)):
            if x not in i:continue
            v=i[x];g[v,v]+=1/r
            if y in i:g[v,i[y]]-=1/r
            elif y in o:b[v,o[y]]+=1/r
            elif y=="drive":w[v]+=1/r
    q=iq*Q_GAIN_S_PER_A
    g[i["cellc"],i["qinput"]]-=q
    b[i["cellc"],o["outd"]]-=q*INTERNAL_ATTEN
    select=[i[p]for p in INPUTS]
    return -gm/C*np.linalg.solve(g,b)[select,:],-gm/C*np.linalg.solve(g,w)[select]


def reference(gm,iq,f):
    a,b=state(gm,iq)
    return np.linalg.solve(2j*np.pi*f*np.eye(4)-a,b)


def pole_max(gm,iq):
    return float(max(np.linalg.eigvals(state(gm,iq)[0]).real))


def crossing(gm):
    a,b=200e-6,250e-6
    if not pole_max(gm,a)<0<pole_max(gm,b):raise ValueError("Expected conditional pole crossing absent")
    for _ in range(48):
        mid=(a+b)/2
        if pole_max(gm,mid)<0:a=mid
        else:b=mid
    return (a+b)/2


def measure(directory):
    topology(directory);rows=[];cases=[];decks={}
    for gm in GMS:
        for iq in Q_CURRENTS:
            a,b=state(gm,iq);p=np.linalg.eigvals(a);stable=bool(max(p.real)<0)
            key=str(len(cases));cases.append({"id":key,"gm_S":gm,"forced_Q_current_A":iq,"ideal_poles_rad_s":[[float(x.real),float(x.imag)]for x in p],
                    "max_real_pole_rad_s":float(max(p.real)),"conditional_stable":stable,"AC_observation_requested":stable})
            if stable:decks[key]=deck(gm,iq)
    actual=ac_responses(decks,FREQS,probes=PROBES)
    for c in cases:
        if not c["conditional_stable"]:continue
        gm,iq=c["gm_S"],c["forced_Q_current_A"]
        for f,obs in zip(FREQS,actual[c["id"]]):
            want=reference(gm,iq,f)
            for ch,z,v in zip(PROBES,obs,want):
                error=float(abs(z-v));rows.append({"case_id":c["id"],"frequency_hz":f,"node":ch,
                    "actual_complex":[float(z.real),float(z.imag)],"independent_complex":[float(v.real),float(v.imag)],
                    "absolute_complex_error":error,"pass":error<=LIMIT})
    wrong=ac_responses({"wrong":deck(GMS[1],50e-6,True)},(1000,),probes=PROBES)["wrong"][0]
    neg=float(max(abs(np.asarray(wrong)-reference(GMS[1],50e-6,1000))))
    if neg<=LIMIT:raise ValueError("Wrong Q feedback polarity escaped check.")
    return {"scope":"conditional_fixed_ideal_gm_documented_Q_current_law_stability_and_AC_only",
            "Q_gain_nominal_S_per_A":Q_GAIN_S_PER_A,"internal_feedback_attenuation":INTERNAL_ATTEN,
            "conditional_pole_crossings_A":[crossing(gm)for gm in GMS],"cases":cases,
            "stable_case_count":len(decks),"unstable_conditional_refusals":len(cases)-len(decks),
            "rows":rows,"observations":len(rows),"passes":sum(v["pass"]for v in rows),"limit":LIMIT,
            "wrong_Q_feedback_polarity_max_complex_difference":neg,
            "actual_oscillation_frequency_measured":False,"actual_SSI2140_model":False,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True);a=p.parse_args()
    print(json.dumps(measure(a.directory),sort_keys=True,separators=(",",":"),allow_nan=False))
