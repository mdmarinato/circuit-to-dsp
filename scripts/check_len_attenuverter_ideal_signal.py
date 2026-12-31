"""Pinned dual Attenuverter ideal signal-scope AC reference.

Exact signal resistors, potentiometer resistance fractions and op-amp pin
identities; explicit ideal +/-5 V references, zero-ohm external input and
100 kΩ bench load. Normalled contacts are fixed reviewed states, not switch
dynamics. Finite TL074, LM4040, LED, power/package, tolerances and hardware
remain outside this diagnostic.
"""
import argparse
import itertools
import json
from pathlib import Path
import sys
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_len_attenuverter_topology import measure as source_review
from scripts.spice_decks import ac_responses

FREQS=(20,125,1000,5000,10000,20000,40000)
FRACTIONS=((.1,.9),(.5,.5),(.9,.1))
LOAD=100000
POT=100000
LIMIT=1e-6
RESISTORS={
 "R3":("100K","IN-1","Net-(U1A--)"),
 "R4":("33K2","IN-1","GAIN-POT-1"),
 "R5":("100K","Net-(U1A--)","Net-(R5-Pad2)"),
 "R6":("200K","OFFSET-1","Net-(U1B--)"),
 "R7":("100K","Net-(R5-Pad2)","Net-(U1B--)"),
 "R8":("200K","Net-(U1B--)","Net-(U1C-+)"),
 "R10":("51R","Net-(U1C-+)","OUT-1"),
 "R11":("100K","IN-2","Net-(U2A--)"),
 "R12":("33K2","IN-2","GAIN-POT-2"),
 "R13":("100K","OUT-1-NORMAL","Net-(U2D--)"),
 "R14":("100K","Net-(U2D--)","Net-(R14-Pad2)"),
 "R15":("100K","Net-(U2A--)","Net-(R15-Pad2)"),
 "R16":("200K","OFFSET-2","Net-(U2B--)"),
 "R17":("200K","Net-(R14-Pad2)","Net-(U2B--)"),
 "R18":("100K","Net-(R15-Pad2)","Net-(U2B--)"),
 "R19":("200K","Net-(U2B--)","Net-(U2C-+)"),
 "R20":("51R","Net-(U2C-+)","OUT-2"),
}
AMPLIFIERS={
 "U1":{"1":"Net-(R5-Pad2)","2":"Net-(U1A--)","3":"GAIN-1",
       "5":"GND","6":"Net-(U1B--)","7":"Net-(U1C-+)"},
 "U2":{"1":"Net-(R15-Pad2)","2":"Net-(U2A--)","3":"GAIN-2",
       "5":"GND","6":"Net-(U2B--)","7":"Net-(U2C-+)",
       "12":"GND","13":"Net-(U2D--)","14":"Net-(R14-Pad2)"},
}


def audit(ledger):
    by={v["ref"]:v for v in ledger}
    if len(by)!=47:raise ValueError("Pinned source population differs.")
    for ref,(v,a,b) in RESISTORS.items():
        if by[ref]["value"]!=v or by[ref]["contacts"]!={"1":a,"2":b}:
            raise ValueError("Signal resistor value or contact differs: "+ref)
    for ref,pins in AMPLIFIERS.items():
        r=by[ref]
        if r["manufacturer_part"]!="TL074BCN" or any(r["contacts"].get(p)!=v for p,v in pins.items()):
            raise ValueError("Signal op-amp part or contact differs: "+ref)
    for i in range(1,5):
        if by[f"RV{i}"]["value"]!="100K":raise ValueError("Potentiometer total resistance differs.")
    if any(by[x]["manufacturer_part"]!="LM4040BIZ-5.0/NOPB" for x in ("U3","U4")):
        raise ValueError("Reference-part identity differs.")


def deck(mask,fractions,driver):
    if len(mask)!=3 or any(type(x) is not bool for x in mask) or tuple(fractions) not in FRACTIONS or driver not in (1,2):
        raise ValueError("Require reviewed fixed bench boundaries.")
    j1,j3,j2=mask;f1,f2=fractions
    rows=[".netlist","VPLUS5 refp 0 DC 5","VMINUS5 refn 0 DC -5",
          (f"VIN1 in1 0 AC {int(driver==1)}" if j1 else "VN1 in1 refp 0"),
          (f"VIN2 in2 0 AC {int(driver==2)}" if j3 else "VN2 in2 in1 0"),
          "R3 in1 sum1a 100k","R4 in1 top1 33.2k","R5 sum1a a1 100k",
          f"RV1TOP top1 gain1 {POT*(1-f1):.17g}",f"RV1BOT gain1 0 {POT*f1:.17g}",
          "EA1 a1 0 gain1 sum1a 1e8",
          "RV2TOP refp off1 50k","RV2BOT off1 refn 50k","R6 off1 sum1b 200k",
          "R7 a1 sum1b 100k","R8 sum1b raw1 200k","EB1 raw1 0 0 sum1b 1e8","R10 raw1 out1 51",
          ("RLOAD1 out1 0 100k" if j2 else "VNOUT1 norm1 out1 0"),
          "R11 in2 sum2a 100k","R12 in2 top2 33.2k","R15 sum2a a2 100k",
          f"RV3TOP top2 gain2 {POT*(1-f2):.17g}",f"RV3BOT gain2 0 {POT*f2:.17g}",
          "EA2 a2 0 gain2 sum2a 1e8",
          "R13 norm1 sum2d 100k","R14 sum2d d2 100k","ED2 d2 0 0 sum2d 1e8",
          "RV4TOP refp off2 50k","RV4BOT off2 refn 50k","R16 off2 sum2b 200k",
          "R17 d2 sum2b 200k","R18 a2 sum2b 100k","R19 sum2b raw2 200k",
          "EB2 raw2 0 0 sum2b 1e8","R20 raw2 out2 51","RLOAD2 out2 0 100k"]
    return "\n".join([*rows,".end",""])


def expected(mask,fractions,driver):
    j1,j3,j2=mask
    a=float(j1 and driver==1)
    b=float(driver==2) if j3 else a
    g1,g2=(2-4*POT*f/(POT+33200) for f in fractions)
    d=LOAD/(LOAD+51)
    o1=g1*a*d
    return np.asarray((o1,(g2*b+(0 if j2 else o1))*d))


def measure(directory):
    source=source_review(directory);audit(source["ledger"])
    variants={};cases=[]
    for mask,fractions,driver in itertools.product(itertools.product((False,True),repeat=3),FRACTIONS,(1,2)):
        key=f"{''.join(str(int(x)) for x in mask)}-{fractions[0]}-{driver}"
        variants[key]=deck(mask,fractions,driver);cases.append((key,mask,fractions,driver))
    obs=ac_responses(variants,FREQS,probes=("out1","out2"))
    rows=[]
    for key,mask,fractions,driver in cases:
        theory=expected(mask,fractions,driver)
        actual=np.asarray(obs[key])
        err=float(np.max(abs(actual-theory[None,:])))
        rows.append({"jack1_patched":mask[0],"jack3_patched":mask[1],"jack2_patched":mask[2],
                     "gain_fraction_from_ground":fractions,"driver":driver,
                     "expected_AC_v":theory.tolist(),"measured_AC_v":[[[float(v.real),float(v.imag)] for v in row] for row in actual],
                     "max_complex_error_v":err,"pass":err<=LIMIT})
    return {"scope":"dual_attenuverter_ideal_fixed_contact_signal_AC_only","source_coverage":source["coverage"],
            "frequency_hz":FREQS,"pot_resistance_fractions":FRACTIONS,"ideal_reference_v":[-5,5],"bench_output_load_ohm":LOAD,
            "absolute_limit_v":LIMIT,"basis_cases":len(rows),"AC_output_observations":len(rows)*len(FREQS)*2,
            "passed":sum(r["pass"] for r in rows),"max_complex_error_v":max(r["max_complex_error_v"] for r in rows),
            "results":rows,"actual_reference_qualified":False,"actual_TL074_qualified":False,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),indent=2,allow_nan=False))
