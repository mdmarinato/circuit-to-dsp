"""Conditional full visible BMC032 signal path, not a native complete graph."""
import argparse
import itertools
import json
import sys
from hashlib import sha256
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_bmc032_intake import pinned
from scripts.check_bmc032_core_ac import A
from scripts.check_bmc032_dual_gang import deck as core_deck,reference as core_reference
from scripts.check_bmc032_blend_dc import deck as blend_deck,reference as blend_reference
from scripts.check_super_vcas_slider_cv import segment
from scripts.spice_decks import ac_responses
PAIRS=((.01,.01),(.25,.9),(.5,.5))
RES=(0.,.5,1.)
BLEND=(0.,.5,1.)
LOAD_CASES=((0.,10000.),(1000.,100000.))
FREQS=(10,50,100,500,1000,5000,10000,20000)
PROBES=("dry","dplus","diff","bp","lp","dryend","wetend","mix","out")
LIMIT=1e-5

def deck(pair,res,invert,blend,rs,load):
    core=[l for l in core_deck(pair,res).splitlines()if l and l not in (".netlist",".end") and not l.startswith("Vdry ")]
    output=[]
    for line in blend_deck(invert,blend,0.,0.,load)[3:-2]:
        name,*tokens=line.split()
        output.append(" ".join([name[0]+"blend"+name[1:],*["bp"if x=="wet"else x for x in tokens]]))
    # Only the forced dry/wet test voltage sources are removed. The
    # original input buffer is inserted; the filtered node is bp.
    return "\n".join([".netlist","Vsource src 0 AC 1",segment("source","src","input",rs),
                       "Rin input inminus 100k","RfbInput dry inminus 100k",f"Einput dry 0 0 inminus {A}",*core,*output,".end",""])
def reference(pair,res,invert,blend,rs,load,hz):
    dry=-100000/(rs+100000)
    plus,diff,bp,lp=[dry*v for v in core_reference(pair,res,hz)]
    d,w,m,o=blend_reference(invert,blend,dry,bp,load)
    return (dry,plus,diff,bp,lp,d,w,m,o)
def measure(directory):
    d=pinned(directory);cases=list(itertools.product(PAIRS,RES,(False,True),BLEND,LOAD_CASES))
    got=ac_responses({str(i):deck(pair,res,inv,b,*load)for i,(pair,res,inv,b,load)in enumerate(cases)},FREQS,probes=PROBES);rows=[]
    for i,(pair,res,inv,b,(rs,l))in enumerate(cases):
        for hz,actual in zip(FREQS,got[str(i)]):
            want=reference(pair,res,inv,b,rs,l,hz);err=max(abs(x-y)for x,y in zip(actual,want))
            rows.append({"forced_gang_pair":pair,"resonance_electrical_fraction":res,"wet_inverted":inv,"blend_electrical_fraction":b,
                         "source_ohm":rs,"load_ohm":l,"frequency_hz":hz,"actual":[[z.real,z.imag]if hasattr(z,"imag")else[z,0.]for z in actual],
                         "expected":[[z.real,z.imag]for z in want],"max_error":float(err),"pass":err<=LIMIT})
    return {"scope":"BMC032_conditional_complete_visible_small_signal_path_not_native_graph",
            "source_sha256":sha256(d["documentation.pdf"]).hexdigest(),"probes":PROBES,"rows":rows,
            "passes":sum(q["pass"]for q in rows),"limit":LIMIT,"actual_supply_and_amplifier_qualified":False,
            "native_graph_qualified":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),sort_keys=True,separators=(",",":"),allow_nan=False))
