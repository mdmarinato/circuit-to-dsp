"""Exact source-backed ideal Filter2 fixed single-channel signal diagnostic.

Fixed explicit electrical resistance fractions; no shaft/taper inference,
physical switch bridge, finite TL074, shared rail or board claim.
"""
import argparse,itertools,json
from pathlib import Path
import sys
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_len_filter2_switch import measure as switch_review
from scripts.spice_decks import ac_responses
FREQS=(20,125,500,1000,5000,10000,20000)
FRACTIONS=(.2,.8)
GAIN=(.25,.75)
SOURCES=(0,1000)
LOADS=(10000,100000)
MODES=("hp","bp","lp")
PROBES=("buffer","filterin","q","hp","bp","lp","out")
LIMIT=1e-5
CASES=tuple(itertools.product((1,2),MODES,FRACTIONS,FRACTIONS,GAIN,SOURCES,LOADS))

def deck(mode,f,q,g,source,load):
    if mode not in MODES or f not in FRACTIONS or q not in FRACTIONS or g not in GAIN or source not in SOURCES or load not in LOADS:raise ValueError("Unknown exact fixed diagnostic boundary.")
    rows=[".netlist",("Vinput jack 0 AC 1" if source==0 else "Vinput ext 0 AC 1")]
    if source:rows.append(f"RS ext jack {source}")
    rows += ["R1 jack 0 1meg","C1 jack plus 1u","R2 plus 0 100k","EBUF buffer 0 plus buffer 1e9",
      f"RGT buffer filterin {50000*(1-g):.17g}",f"RGB filterin 0 {50000*g:.17g}",
      "R3 filterin amin 10k","R4 amin a 22k","EA a 0 0 amin 1e9",
      "R5 a q 22k",f"R6 q qr 1k",f"RQ qr 0 {50000*(1-q):.17g}","R7 bp q 10k",
      "R8 lp hmin 15k","R9 hp hmin 15k","EH hp 0 q hmin 1e9",
      f"RFT1 hp fw1 {10000*(1-f):.17g}",f"RFB1 fw1 fb1 {10000*f:.17g}","R10 fb1 0 68","R11 fw1 bmin 10k","C2 bmin bp 2.2n","EB bp 0 0 bmin 1e9",
      f"RFT2 bp fw2 {10000*(1-f):.17g}",f"RFB2 fw2 fb2 {10000*f:.17g}","R12 fb2 0 68","R13 fw2 lmin 10k","C3 lmin lp 2.2n","EL lp 0 0 lmin 1e9",
      f"RGT2 {mode} gainout {50000*(1-g):.17g}",f"RGB2 gainout 0 {50000*g:.17g}",
      "C4 gainout op 1u","R14 op 0 1meg","R15 omin out 100k","C5 omin raw 22p","EO raw 0 op omin 1e9","R16 raw out 51",f"RLOAD out 0 {load}"]
    return "\n".join(rows+[".end",""])

def parallel(a,b):return 1/(1/a+1/b)
def expected(mode,f,q,g,source,load,hz):
    s=2j*np.pi*hz
    zc=1/(s*1e-6);zin=parallel(1e6,zc+1e5)
    buf=zin/(source+zin)*1e5/(zc+1e5)
    bottom=parallel(50000*g,10000);fi=buf*bottom/(50000*(1-g)+bottom)
    a=-2.2*fi;conductance=1/22000+1/(1000+50000*(1-q))+1/10000
    bottom=parallel(10000*f+68,10000);k=bottom/(10000*(1-f)+bottom)
    t=-k/(s*10000*2.2e-9)
    hp=(2*a/(22000*conductance))/(1+t*t-2*t/(10000*conductance))
    bp=t*hp;lp=t*bp;qv=(a/22000+bp/10000)/conductance
    selected={"hp":hp,"bp":bp,"lp":lp}[mode]
    zload=zc+1e6;bot=parallel(50000*g,zload)
    plus=selected*bot/(50000*(1-g)+bot)*1e6/zload
    out=plus*(1+s*22e-12*(100000+51))/(1+s*22e-12*(100000+100000*51/load+51))
    return np.array([buf,fi,qv,hp,bp,lp,out])
def measure(directory):
    r=switch_review(directory)
    if r["derived_fixed_mode_if_bridge_present"]!={"up":["HP"],"center":["BP"],"down":["LP"]} or r["actual_bridge_copper_continuity_qualified"] is not False:
        raise ValueError("Fixed diagnostic switch scope differs.")
    decks={str(i):deck(mode,f,q,g,s,l) for i,(_,mode,f,q,g,s,l) in enumerate(CASES)}
    # A swapped mode is an explicit control, not a claimed source mutation.
    decks["wrong_mode"]=deck("hp",.2,.2,.25,1000,10000)
    decks["wrong_frequency"]=deck("bp",.8,.2,.25,1000,10000)
    decks["wrong_spice_mega_unit"]=deck("bp",.2,.2,.25,1000,10000).replace("1meg","1M")
    actual=ac_responses(decks,FREQS,probes=PROBES);rows=[]
    for i,(channel,mode,f,q,g,source,load) in enumerate(CASES):
        target=np.asarray([expected(mode,f,q,g,source,load,hz) for hz in FREQS]);v=np.asarray(actual[str(i)])
        err=float(np.max(abs(v-target)))
        rows.append({"channel":channel,"mode":mode,"frequency_resistance_fraction":f,"Q_resistance_fraction":q,"gain_resistance_fraction":g,
          "source_ohm":source,"load_ohm":load,"max_complex_error_v":err,"max_output_gain_v_per_unit":float(np.max(abs(v[:,-1]))),
          "pass":err<=LIMIT})
    target=np.asarray([expected("bp",.2,.2,.25,1000,10000,hz) for hz in FREQS])
    controls=[]
    for label in ("wrong_mode","wrong_frequency","wrong_spice_mega_unit"):
        error=float(np.max(abs(np.asarray(actual[label])-target)))
        controls.append({"control":label,"error_v":error,"refused":error>LIMIT})
    return {"scope":"exact_fixed_resistance_ideal_single_channel_Filter2_signal_diagnostic_only","probe_nodes":PROBES,
        "frequencies_hz":FREQS,"limit_v":LIMIT,"rows":rows,"negative_controls":controls,
        "independent_single_channel_patched_inputs_only":True,"ganged_tracks_assumed_equal_resistance_fraction_only":True,
        "actual_pot_taper_qualified":False,"actual_switch_bridge_qualified":False,"actual_vendor_model_qualified":False,
        "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True);a=p.parse_args()
    print(json.dumps(measure(a.directory),separators=(",",":"),allow_nan=False))
