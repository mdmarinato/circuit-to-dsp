"""Actual isolated translated TL072 VCF-SV output stage with forced ports.

Original CEM3320 outputs are not solved; three ideal independent drives and
fixed wiper resistance fractions replace only this unqualified boundary.
"""
import argparse,itertools,json,sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_len_vcf_sv_output_passive import FRACTIONS,DRIVES,FREQS,reference,deck as passive_deck,audit
from scripts.check_len_vcf_sv_topology import measure as topology
from scripts.check_len_adder_signal_reference import model_bytes,TL072_SHA
from scripts.check_len_buff_mult_tl074 import translate_linear_poly
from scripts.spice_decks import ac_responses
LOADS=(10000,100000)
RAILS=(12,15)
LIMIT_DB=.1
LIMIT_DEG=2.
ZERO_LIMIT=1e-9

def deck(model,q,drive,load,rail):
    original=passive_deck(q,drive).replace("Rbp bpcoupled 0 68k","Rbp bpcoupled minusbp 68k").replace(".end\n","")
    extra=[f"Vplus vp 0 {rail}",f"Vminus vn 0 {-rail}",
           "Rfbp ampbp minusbp 100k","Xbp 0 minusbp vp vn ampbp TL072",
           "Rgm minusm 0 100k","Rfm ampm minusm 100k","Xmp plus minusm vp vn ampm TL072",
           "Rseriesm ampm outm 1k","Rseriesb ampbp outb 1k",f"Rloadm outm 0 {load}",f"Rloadb outb 0 {load}"]
    return original+"\n".join(extra+[model.strip(),".end",""])

def target(q,drive,load,f):
    _,m,b=reference(q,drive,f);factor=load/(load+1000)
    return (m*2*factor,-b*100000/68000*factor)

def measure(directory,model_path):
    t=topology(directory);audit(t);p={v["ref"]:v for v in t["ledger"]}
    for ref,value,nets in (("R28","100K",{"GND","Net-(U3A--)"}),("R30","100K",{"Net-(U3A--)","OUT-AUDIO-LP-HP"}),
                           ("R29","100K",{"Net-(U3B--)","OUT-AUDIO-BP"}),("R31","1K",{"OUT-AUDIO-LP-HP","Net-(J5-PadT)"}),
                           ("R32","1K",{"OUT-AUDIO-BP","Net-(J6-PadT)"})):
        if p[ref]["value"]!=value or set(p[ref]["contacts"].values())!=nets:raise ValueError("Original output stage differs.")
    original=model_bytes(model_path,TL072_SHA)
    try:
        ac_responses({"original":deck(original,.5,"LP",100000,12)},(1000,),probes=("outm","outb"))
        original_status="observed_not_independently_qualified"
    except ValueError:original_status="original_execution_refused"
    model=translate_linear_poly(original);cases=list(itertools.product(FRACTIONS,DRIVES,LOADS,RAILS))
    actual=ac_responses({str(i):deck(model,*v) for i,v in enumerate(cases)},FREQS,probes=("outm","outb"));rows=[]
    for i,(q,drive,load,rail) in enumerate(cases):
        for f,data in zip(FREQS,actual[str(i)]):
            for node,z,w in zip(("morph_jack","BP_jack"),data,target(q,drive,load,f)):
                row={"fixed_LP_to_wiper_fraction":q,"forced_drive":drive,"load_ohm":load,"rail_v":rail,"frequency_hz":f,"node":node,
                     "actual_complex":[float(z.real),float(z.imag)],"ideal_complex":[float(w.real),float(w.imag)]}
                if abs(w)==0:row.update(zero_target=True,absolute_error_v=float(abs(z)),**{"pass":bool(abs(z)<=ZERO_LIMIT)})
                else:
                    ratio=z/w;db=float(abs(20*np.log10(abs(ratio))));deg=float(abs(np.angle(ratio,deg=True)))
                    row.update(zero_target=False,error_db=db,error_deg=deg,**{"pass":db<=LIMIT_DB and deg<=LIMIT_DEG})
                rows.append(row)
    return {"scope":"actual_isolated_translated_TL072_VCF_SV_output_only","model_sha256":TL072_SHA,"original_attempt":original_status,
            "limit_db":LIMIT_DB,"limit_deg":LIMIT_DEG,"zero_limit_v":ZERO_LIMIT,"rows":rows,
            "CEM3320_outputs_qualified":False,"exact_packaged_TL072BCP_qualified":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True);p.add_argument("--tl072",type=Path,required=True);a=p.parse_args()
    print(json.dumps(measure(a.directory,a.tl072),sort_keys=True,separators=(",",":"),allow_nan=False))
