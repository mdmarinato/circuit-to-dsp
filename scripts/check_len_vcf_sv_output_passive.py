"""Forced independent HP/LP/BP ports, original morph/coupling passive network.

No CEM3320 behavior or control law, no inferred pot curve; fixed resistance
fractions with explicit ideal input drivers and virtual ground at BP amp.
"""
import argparse,itertools,json,sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_len_vcf_sv_topology import measure as topology
from scripts.spice_decks import ac_responses
FRACTIONS=(0.,.1,.5,.9,1.)
DRIVES=("LP","HP","BP")
FREQS=(.1,1,10,100,1000,10000,20000)
LIMIT=1e-10

def audit(t):
    p={v["ref"]:v for v in t["ledger"]}
    for k,val,nets in (("RV5","100K",{"OUT-LP","OUT-HP","OUT-LP-HP"}),("C15","4U7",{"OUT-LP-HP","Net-(U3A-+)"}),
                       ("R26","1M",{"Net-(U3A-+)","GND"}),("C13","4U7",{"Net-(U1B-OUT)","/OUT-BP"}),
                       ("R27","68K",{"/OUT-BP","Net-(U3B--)"})):
        if p[k]["value"]!=val or set(p[k]["contacts"].values())!=nets:raise ValueError("Exact original passive output network differs.")

def deck(q,drive):
    l=100000*q;h=100000*(1-q)
    return "\n".join([".netlist",f"Vlp lp 0 AC {int(drive=='LP')}",f"Vhp hp 0 AC {int(drive=='HP')}",f"Vbp bp 0 AC {int(drive=='BP')}",
                      f"Rlo lp morph {l:.17g}" if l else "Vlo lp morph 0",
                      f"Rhi hp morph {h:.17g}" if h else "Vhi hp morph 0",
                      "Cmorph morph plus 4.7u","Rbias plus 0 1meg","Cbp bp bpcoupled 4.7u","Rbp bpcoupled 0 68k",".end",""])

def reference(q,drive,f):
    l=100000*q;h=100000*(1-q);w=2j*np.pi*f
    zc=1/(w*4.7e-6);vth=int(drive=="LP")*(1-q)+int(drive=="HP")*q;rth=l*h/(l+h)
    morph=vth*(zc+1e6)/(rth+zc+1e6)
    plus=vth*1e6/(rth+zc+1e6)
    bp=int(drive=="BP")*68000/(68000+zc)
    return morph,plus,bp

def measure(directory):
    audit(topology(directory));cases=list(itertools.product(FRACTIONS,DRIVES))
    decks={str(i):deck(q,d) for i,(q,d) in enumerate(cases)}
    decks["wrong_coupling"]=deck(.5,"LP").replace("Cmorph morph plus 4.7u","Cmorph morph plus 470n")
    actual=ac_responses(decks,FREQS,probes=("morph","plus","bpcoupled"));rows=[]
    for i,(q,d) in enumerate(cases):
        target=np.asarray([reference(q,d,f) for f in FREQS]);err=float(np.max(abs(np.asarray(actual[str(i)])-target)))
        rows.append({"fixed_LP_to_wiper_fraction":q,"forced_drive":d,"max_complex_error_v":err,"pass":err<=LIMIT})
    wrong=float(np.max(abs(np.asarray(actual["wrong_coupling"])-np.asarray([reference(.5,"LP",f) for f in FREQS]))))
    return {"scope":"actual_isolated_VCF_SV_passive_morph_and_BP_coupling_only","frequencies_hz":FREQS,"rows":rows,
            "observations":len(rows)*len(FREQS)*3,"limit_v":LIMIT,"negative_control":{"wrong_coupling_max_error_v":wrong,"refused":wrong>LIMIT},
            "CEM3320_outputs_qualified":False,"actual_pot_curve_qualified":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True);a=p.parse_args()
    print(json.dumps(measure(a.directory),sort_keys=True,separators=(",",":"),allow_nan=False))
