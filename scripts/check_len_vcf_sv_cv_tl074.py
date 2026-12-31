"""Actual translated TL074 CV summing chain, bounded explicit chip ports.

Frequency port uses literal RT1 at its nominal 1 kΩ and no chip loading;
resonance port is externally held at 0 V to measure delivered current.
No CEM3320 control law, saturation prediction, temperature or calibration.
Ideal algebra remains a diagnostic even when it exceeds the rail.
"""
import argparse,itertools,json,sys,subprocess
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_len_vcf_sv_cv_passive import FRACTIONS,NORMALS,STIMULI,TRIMS,deck as pass_deck,reference as pass_ref,audit
from scripts.check_len_vcf_sv_topology import measure as topology
from scripts.check_len_adder_signal_reference import model_bytes,TL074_SHA
from scripts.check_len_buff_mult_tl074 import translate_linear_poly
from scripts import check_len_lfo_analog_threshold as dc_worker

SCALE_TRIM=4700.
PROBES=("fout","dout","aout","freqpin","i(vq)")
LIMITS=np.array((.02,.02,.02,.0005,2e-7))
RAIL=12.

def audit_chain(t):
    audit(t);p={v["ref"]:v for v in t["ledger"]}
    for k,v,nets in (("R11","100K",{"Net-(U2C--)","Net-(R11-Pad2)"}),("R13","47K",{"Net-(R11-Pad2)","Net-(R13-Pad2)"}),
        ("RV7","10K",{"Net-(R13-Pad2)","Net-(U1F-FREQ-CTRL)"}),("RT1","1K",{"GND","Net-(U1F-FREQ-CTRL)"}),
        ("R10","100K",{"Net-(U2D--)","Net-(R10-Pad2)"}),("R12","100K",{"Net-(R10-Pad2)","Net-(U2A--)"}),
        ("R16","100K",{"Net-(U2A--)","Net-(R16-Pad2)"}),("R19","100K",{"Net-(R16-Pad2)","Net-(U1E-Q-CTRL)"}),
        ("R21","2M61",{"-12V","Net-(U1E-Q-CTRL)"})):
        if p[k]["value"]!=v or set(p[k]["contacts"].values())!=nets:raise ValueError("Original CV summing chain differs: "+k)
    if p["U2"]["manufacturer_part"]!="TL074BCN":raise ValueError("Original TL074 part differs.")

def deck(model,q,normal,stim,trim):
    lines=pass_deck(q,normal,stim,trim)
    lines=[v for v in lines[:-2] if not v.startswith(("Vfreq ","Vresd ","Vresa "))]
    lines += ["Xfreq 0 sf rail neg fout TL074","Rdfr fout sf 100k","Rfscale fout tune2 47k",f"RVscale tune2 freqpin {SCALE_TRIM:.17g}","RT1 freqpin 0 1k",
        "Xresd 0 sd rail neg dout TL074","Rdfb dout sd 100k","R12 dout sa 100k",
        "Xresa 0 sa rail neg aout TL074","Rafb aout sa 100k","R19 aout qpin 100k","R21 neg qpin 2.61meg","Vq qpin 0 0"]
    return lines+model.strip().splitlines()+[".op",".end"]

def reference(q,normal,stim,trim):
    *_,fi,di,ai=pass_ref(q,normal,stim,trim)
    f=-1e5*fi;d=-1e5*di;a=-1e5*ai-d
    freq=f*1000/(47000+SCALE_TRIM+1000)
    current=a/100000-12/2610000
    return np.array((f,d,a,freq,current))

def run(lines):
    q=subprocess.run([sys.executable,"-m","scripts.check_len_vcf_sv_cv_tl074","--worker"],input=json.dumps(lines),
        text=True,capture_output=True,cwd=ROOT,check=True,timeout=30)
    return json.loads(q.stdout)

def measure(directory,model_path):
    audit_chain(topology(directory));original=model_bytes(model_path,TL074_SHA);model=translate_linear_poly(original)
    rows=[]
    for q,normal,stim,trim in itertools.product(FRACTIONS,NORMALS,STIMULI,TRIMS):
        want=reference(q,normal,stim,trim);actual=run(deck(model,q,normal,stim,trim))["values"]
        error=abs(np.asarray(actual)-want)
        rows.append({"fixed_fraction":q,"pitch_normal":normal,"stimuli_v":stim,"tune_trim_ohm":trim,
            "ideal_requires_output_beyond_rail":bool(np.any(abs(want[:3])>RAIL)),
            "actual":actual,"ideal":want.tolist(),"absolute_errors":error.tolist(),"pass":bool(np.all(error<=LIMITS))})
    return {"scope":"actual_isolated_translated_TL074_CV_summing_chain_forced_chip_ports","model_sha256":TL074_SHA,
        "probes":PROBES,"units":["V","V","V","V","A"],"limits":LIMITS.tolist(),"scale_trim_ohm":SCALE_TRIM,
        "RT1_nominal_ohm":1000,"frequency_port_chip_loading_included":False,"resonance_port_forced_v":0.,
        "rows":rows,"observations":len(rows)*len(PROBES),"CEM3320_control_law_qualified":False,
        "actual_package_TL074BCN_qualified":False,"thermal_tracking_qualified":False,
        "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path);p.add_argument("--tl074",type=Path);p.add_argument("--worker",action="store_true");a=p.parse_args()
    if a.worker:
        dc_worker.PROBES=PROBES
        print(json.dumps(dc_worker.worker(json.load(sys.stdin)),allow_nan=False))
    elif a.directory and a.tl074:print(json.dumps(measure(a.directory,a.tl074),sort_keys=True,separators=(",",":"),allow_nan=False))
    else:p.error("Require pinned original and macro.")
