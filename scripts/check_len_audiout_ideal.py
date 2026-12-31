"""Original Audiout literal passive network with explicit ideal AC amplifier bench.

Six ideal feedback amplifiers and ideal rails are a diagnostic replacement
only, not TL072/TL074/LM4808 operating or output-drive models.
"""
import argparse
import itertools
import json
from pathlib import Path
import sys
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_len_audiout_topology import measure as source_review
from scripts.spice_decks import ac_responses

FREQS=(20,75,125,1000,5000,10000,20000)
MASKS=tuple(itertools.product((False,True),repeat=2))
FRACTIONS=((.5,.5,.5,.5),(.25,.75,.75,.25))
LOADS=((32,10000),(250,600))
RS=1000
POT=100000
COMMON_LOAD=100000
LIMIT=2e-6
PROBES=("inl","inr","prel","prer","phonewl","phonewr","linewl","linewr",
        "lpos","lneg","rpos","rneg","phonel","phoner","bias")


def deck(mask,q,driver,load):
    if mask not in MASKS or tuple(q) not in FRACTIONS or driver not in (0,1) or load not in LOADS:
        raise ValueError("Require explicit reviewed bench fixture.")
    phone,diff=load
    rows=[".netlist","VP vplus 0 12","VM vminus 0 -12","V5 v5 0 5",
          "C1 vplus 0 10u","C2 0 vminus 10u","C3 v5 0 10u","C4 vplus 0 100n","C5 0 vminus 100n","C6 v5 0 100n","C7 vplus 0 100n","C8 0 vminus 100n",
          "R19 v5 bias 100k","R20 bias 0 100k","C15 bias 0 1u"]
    for side,s in enumerate(("l","r")):
        if mask[side]:rows.extend((f"VX{s} src{s} 0 AC {int(side==driver)}",f"RS{s} src{s} in{s} {RS}"))
        elif side==0:rows.append("VNl inl 0 0")
        else:rows.append("VNr inr inl 0")
        rows.extend((f"RSH{s} in{s} 0 100k",f"CIN{s} in{s} cin{s} 10u",f"RIN{s} cin{s} sum{s} 150k",
                     f"RFB{s} sum{s} pre{s} 47k",f"CFB{s} sum{s} pre{s} 47p",f"EPRE{s} pre{s} 0 0 sum{s} 1e8",
                     f"RPT{s} pre{s} phonew{s} {POT*(1-q[side]):.17g}",f"RPB{s} phonew{s} 0 {POT*q[side]:.17g}",
                     f"CPIN{s} phonew{s} pc{s} 4.7u",f"RPIN{s} pc{s} psum{s} 3.9k",f"RPFB{s} psum{s} praw{s} 3.9k",
                     f"EPHONE{s} praw{s} 0 bias psum{s} 1e8",f"CPOUT{s} praw{s} phone{s} 220u",f"RHP{s} phone{s} 0 {phone}",
                     f"RFEED{s} pre{s} ltop{s} 10k",f"RLT{s} ltop{s} linew{s} {POT*(1-q[side+2]):.17g}",f"RLB{s} linew{s} 0 {POT*q[side+2]:.17g}",
                     f"RLIN{s} linew{s} lsum{s} 10k",f"RLF{s} lsum{s} posraw{s} 43.2k",f"EPOS{s} posraw{s} 0 0 lsum{s} 1e8",
                     f"RNP{s} linew{s} nplus{s} 10k",f"RNG{s} nsum{s} 0 10k",f"RNF{s} nsum{s} negraw{s} 33.2k",
                     f"ENEG{s} negraw{s} 0 nplus{s} nsum{s} 1e8",
                     f"ROPOS{s} posraw{s} {s}pos 100",f"RONEG{s} negraw{s} {s}neg 100",
                     f"RDIFF{s} {s}pos {s}neg {diff}",f"RCP{s} {s}pos 0 {COMMON_LOAD}",f"RCN{s} {s}neg 0 {COMMON_LOAD}"))
    return "\n".join([*rows,".end",""])


def parallel(a,b):return a*b/(a+b)


def expected(mask,q,driver,load):
    f=np.asarray(FREQS);jw=2j*np.pi*f
    phone,diff=load
    zin=150000+1/(jw*10e-6);shunt=parallel(100000,zin)
    if not mask[1]:
        left=float(mask[0] and driver==0)*parallel(shunt,shunt)/(RS+parallel(shunt,shunt))
        inputs=(left,left)
    else:inputs=tuple(float(mask[j] and driver==j)*shunt/(RS+shunt) for j in range(2))
    zf=parallel(47000,1/(jw*47e-12))
    pre=tuple(-x*zf/zin for x in inputs)
    phonew=[];linew=[];pos=[];neg=[];hout=[]
    for side in range(2):
        phin=3900+1/(jw*4.7e-6)
        bottom=parallel(POT*q[side],phin)
        v=pre[side]*bottom/(POT*(1-q[side])+bottom)
        phonew.append(v);hout.append(-v*3900/phin*phone/(phone+1/(jw*220e-6)))
        bottom=parallel(POT*q[side+2],10000)
        v=pre[side]*bottom/(10000+POT*(1-q[side+2])+bottom)
        linew.append(v)
        effective=parallel(COMMON_LOAD,diff/2)
        terminal=4.32*v*effective/(100+effective)
        pos.append(-terminal);neg.append(terminal)
    return np.column_stack((*inputs,*pre,*phonew,*linew,pos[0],neg[0],pos[1],neg[1],*hout,np.zeros(len(f))))


def measure(directory):
    source=source_review(directory)
    if source["coverage"]["observed_contact_count"]!=199:raise ValueError("Original source ledger differs.")
    cases=list(itertools.product(MASKS,FRACTIONS,range(2),LOADS))
    actual=ac_responses({str(i):deck(*args) for i,args in enumerate(cases)},FREQS,probes=PROBES)
    rows=[]
    for i,(mask,q,driver,load) in enumerate(cases):
        result=np.asarray(actual[str(i)])
        error=float(np.max(abs(result-expected(mask,q,driver,load))))
        rows.append({"jack_patched":mask,"pot_resistance_fractions":q,"driver":driver,
                     "headphone_load_ohm":load[0],"balanced_differential_load_ohm":load[1],"max_complex_error_v":error,"pass":error<=LIMIT})
    base_args=((True,False),FRACTIONS[0],0,LOADS[0])
    original=deck(*base_args)
    mutations={"wrong_input_normal":original.replace("VNr inr inl 0","VNr inr 0 0"),
               "removed_input_coupling":original.replace("CINl inl cinl 10u","Rshort inl cinl 1e-6"),
               "missing_feedback_compensation":original.replace("CFBl suml prel 47p\n",""),
               "wrong_balanced_feedback":original.replace("RNFl nsuml negrawl 33.2k","RNFl nsuml negrawl 43.2k")}
    if any(s==original for s in mutations.values()):raise ValueError("Mutation did not alter original diagnostic.")
    observed=ac_responses(mutations,FREQS,probes=PROBES)
    controls=[]
    for name,value in observed.items():
        error=float(np.max(abs(np.asarray(value)-expected(*base_args))))
        controls.append({"control":name,"max_complex_error_v":error,"refused":error>LIMIT})
    return {"scope":"literal_audiout_passive_signal_network_with_explicit_ideal_feedback_amplifiers_only",
            "frequencies_hz":FREQS,"input_masks":MASKS,"pot_resistance_fractions":FRACTIONS,"loads":LOADS,
            "source_ohm":RS,"balanced_common_load_ohm":COMMON_LOAD,"probes":PROBES,"limit_v":LIMIT,
            "basis_cases":len(rows),"AC_probe_observations":len(rows)*len(FREQS)*len(PROBES),
            "passed":sum(v["pass"] for v in rows),"max_error_v":max(v["max_complex_error_v"] for v in rows),
            "results":rows,"negative_controls":controls,"actual_amplifiers_qualified":False,"actual_headphone_drive_qualified":False,
            "actual_power_qualified":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),separators=(",",":"),allow_nan=False))
