"""Ideal dual-mixer AC signal-scope diagnostic, explicit open detector boundary.

Use literal 100k pots and their load, four 5.6 pF feedback capacitors,
100k stages, 51 ohm series outputs and the static output normal. The diode
detector is explicitly open in this diagnostic; no assertion that the
original diode remains open, no indicator/power or physical qualification.
"""
import argparse
import itertools
import json
from pathlib import Path
import sys
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_len_mixer2_topology import measure as source_review
from scripts.spice_decks import ac_responses

FREQS=(20,125,1000,5000,10000,20000,40000)
PATTERNS=((False,)*6,(True,)*6)+tuple(tuple(j==i for j in range(6)) for i in range(6))+tuple(tuple(j!=i for j in range(6)) for i in range(6))+((True,True,True,False,False,False),(False,False,False,True,True,True))
FRACTIONS=((.5,)*8,(.25,.5,.75,.25,.75,.5,.25,.75))
SOURCE_R=1000
POT=100000
R=100000
C=5.6e-12
LOAD=100000
LIMIT=2e-6
PROBES=("gain1","gain2","raw1","raw2","out1","out2")


def deck(mask,output1_patched,fractions,driver):
    if tuple(mask) not in PATTERNS or any(type(x) is not bool for x in mask) or type(output1_patched) is not bool or tuple(fractions) not in FRACTIONS or driver not in range(6):
        raise ValueError("Require fixed reviewed test boundaries.")
    rows=[".netlist"]
    for j in range(6):
        node=f"in{j+1}";w=f"w{j+1}";frac=fractions[j+(j>=3)]
        if mask[j]:rows.extend((f"Vx{j+1} src{j+1} 0 AC {int(driver==j)}",f"RS{j+1} src{j+1} {node} {SOURCE_R}"))
        else:rows.append(f"VN{j+1} {node} 0 0")
        rows.extend((f"RPT{j+1} {node} {w} {POT*(1-frac):.17g}",f"RPB{j+1} {w} 0 {POT*frac:.17g}",
                     f"RIN{j+1} {w} s{1 if j<3 else 2} 100k"))
    for k,frac in ((1,fractions[3]),(2,fractions[7])):
        rows.extend((f"RFA{k} s{k} gain{k} 100k",f"CFA{k} s{k} gain{k} 5.6p",f"EA{k} gain{k} 0 0 s{k} 1e8",
                     f"RGPT{k} gain{k} gw{k} {POT*(1-frac):.17g}",f"RGPB{k} gw{k} 0 {POT*frac:.17g}",
                     f"RIB{k} gw{k} t{k} 100k",f"RFB{k} t{k} raw{k} 100k",f"CFB{k} t{k} raw{k} 5.6p",
                     f"EB{k} raw{k} 0 0 t{k} 1e8",f"RO{k} raw{k} out{k} 51",
                     f"Rdet{k} det{k} 0 100k",f"Cdet{k} det{k} 0 100n"))
    rows.extend(("RL1 out1 0 100k" if output1_patched else "Vnormal norm1 out1 0",
                 "R15 norm1 s2 100k","RL2 out2 0 100k"))
    # With output 1 patched, R15's normal side is open, not driven zero.
    # The detector diode is omitted as an explicit open-branch test only.
    return "\n".join([*rows,".end",""])


def wiper(frac,rs):
    bottom=POT*frac;parallel=bottom*R/(bottom+R)
    return parallel/(rs+POT*(1-frac)+parallel)


def expected(mask,output1_patched,fractions,driver):
    f=np.asarray(FREQS);z=1/(1+2j*np.pi*f*R*C)
    inputs=[float(mask[j] and j==driver)*wiper(fractions[j+(j>=3)],SOURCE_R) for j in range(6)]
    gain1=-z*sum(inputs[:3]);raw1=-z*wiper(fractions[3],0)*gain1;out1=raw1*LOAD/(LOAD+51)
    gain2=-z*(sum(inputs[3:])+(0 if output1_patched else out1))
    raw2=-z*wiper(fractions[7],0)*gain2;out2=raw2*LOAD/(LOAD+51)
    return np.column_stack((gain1,gain2,raw1,raw2,out1,out2))


def measure(directory):
    source=source_review(directory)
    if source["coverage"]["observed_contact_count"]!=226:raise ValueError("Exact ledger not confirmed.")
    cases=list(itertools.product(PATTERNS,(False,True),FRACTIONS,range(6)))
    actual=ac_responses({str(i):deck(mask,patched,q,driver) for i,(mask,patched,q,driver) in enumerate(cases)},FREQS,probes=PROBES)
    rows=[]
    for i,(mask,patched,q,driver) in enumerate(cases):
        ref=np.asarray(actual[str(i)]);target=expected(mask,patched,q,driver)
        err=float(np.max(abs(ref-target)))
        rows.append({"jack_patched":mask,"output1_patched":patched,"pot_resistance_fractions":q,"driver":driver,
                     "max_complex_error_v":err,"pass":err<=LIMIT})
    nominal=deck((True,)*6,False,FRACTIONS[0],0)
    mutant=nominal.replace("CFA1 s1 gain1 5.6p\n","")
    if mutant==nominal:raise ValueError("Compensation control did not alter deck.")
    observed=ac_responses({"omitted_feedback_cap":mutant},FREQS,probes=PROBES)["omitted_feedback_cap"]
    error=float(np.max(abs(np.asarray(observed)-expected((True,)*6,False,FRACTIONS[0],0))))
    return {"scope":"ideal_dual_mixer_signal_AC_explicit_open_detector_only","frequency_hz":FREQS,
            "input_masks":PATTERNS,"pot_resistance_fractions":FRACTIONS,"external_source_ohm":SOURCE_R,"output_fixture_load_ohm":LOAD,
            "probes":PROBES,"limit_v":LIMIT,"basis_cases":len(rows),"AC_probe_observations":len(rows)*len(FREQS)*len(PROBES),
            "passed":sum(v["pass"] for v in rows),"max_error_v":max(v["max_complex_error_v"] for v in rows),
            "results":rows,"negative_control":{"control":"omitted_first_feedback_cap","max_error_v":error,"refused":error>LIMIT},"detector_diode_condition":"explicit open diagnostic, not actual conduction",
            "all_input_masks_tested":False,"actual_TL074_qualified":False,"actual_indicator_qualified":False,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),separators=(",",":"),allow_nan=False))
