"""Forced translated TL074 comparator switching diagnostic, not free oscillator.

Original R2/R3/R4/C3 summing network, RATE pot and 300k virtual-ground loading,
square output divider and explicit external load. External triangle range
drive replaces the integrator. No BJT/LED/package loading, physical switch,
startup, closed-loop oscillation or hardware qualification.
"""
import argparse,itertools,json,math,subprocess,sys
from pathlib import Path
from tempfile import TemporaryDirectory
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from circuit2dsp.spice_runtime import load_spice
from scripts.check_len_lfo_analog_topology import measure as topology
from scripts.check_len_adder_signal_reference import model_bytes,TL074_SHA
from scripts.check_len_buff_mult_tl074 import translate_linear_poly
from scripts.check_len_lfo_analog_passive import LOADS

RAILS=(12,15)
FRACTIONS=(.1,.5,.9)
RISE_START=.005
RISE_END=.055
FALL_END=.105
END=.11
MAXSTEP=5e-6


def deck(model,rail,fraction,load):
    if rail not in RAILS or fraction not in FRACTIONS or load not in LOADS:raise ValueError("Unreviewed boundary.")
    top=100000*(1-fraction);bottom=220+100000*fraction
    return ("Forced original LFO translated comparator\n"
          f"Vplus vp 0 {rail}\nVminus vn 0 {-rail}\n"
          f"Vdrive rang 0 PWL(0 -8 {RISE_START} -8 {RISE_END} 8 {FALL_END} -8 {END} -8)\n"
          "R2 rang sum 100k\nR3 vp sum 4.7meg\nR4 fb sum 200k\nC3 fb sum 47p\n"
          f"Rtop fb rate {top:.17g}\nRbottom rate 0 {bottom:.17g}\nRtiming rate 0 300k\n"
          f"R5 fb square 11k\nR6 square 0 10k\nRload square 0 {load}\n"
          "Xcomp sum 0 vp vn fb TL074\n"+model+"\n.end\n")


def worker(text):
    lib=load_spice();lib.ngSpice_Init(*([None]*7))
    def command(s):
        if lib.ngSpice_Command(s.encode()):raise RuntimeError("ngspice command refused.")
    with TemporaryDirectory() as tmp:
        path=Path(tmp)/"forced.cir";path.write_text(text);result=Path(tmp)/"trace.txt"
        command(f"source {path}");command("unset wr_singlescale");command("set numdgt=16")
        command(f"tran {MAXSTEP:.17g} {END:.17g} 0 {MAXSTEP:.17g}")
        command(f"wrdata {result} v(rang) v(sum) v(fb) v(square) v(rate)")
        values=np.loadtxt(result)
    if values.ndim!=2 or values.shape[1]!=10 or not np.isfinite(values).all():raise ValueError("Incomplete comparator trace.")
    t=values[:,0];rang=values[:,1];summ=values[:,3];fb=values[:,5];square=values[:,7];rate=values[:,9]
    if not np.all(np.diff(t)>0) or t[-1]<END-1e-9:raise ValueError("Incomplete comparator time grid.")
    ref=np.interp(t,[0,RISE_START,RISE_END,FALL_END,END],[-8,-8,8,-8,-8])
    error=float(np.max(abs(rang-ref)))
    if error>1e-7:raise ValueError("Forced range drive differs.")
    # Crossings of the actual feedback output through zero, not a predicted
    # threshold substituted in place of a transient.
    rising=np.flatnonzero((fb[:-1]<0)&(fb[1:]>=0))
    falling=np.flatnonzero((fb[:-1]>0)&(fb[1:]<=0))
    def crossings(indices):
        rows=[]
        for i in indices:
            q=-fb[i]/(fb[i+1]-fb[i]);tc=float(t[i]+q*(t[i+1]-t[i]))
            rows.append({"time_s":tc,"forced_range_v":float(rang[i]+q*(rang[i+1]-rang[i])),
                         "summing_v":float(summ[i]+q*(summ[i+1]-summ[i]))})
        return rows
    return {"rising_crossings":crossings(rising),"falling_crossings":crossings(falling),
            "feedback_v_min":float(np.min(fb)),"feedback_v_max":float(np.max(fb)),
            "square_v_min":float(np.min(square)),"square_v_max":float(np.max(square)),
            "rate_v_min":float(np.min(rate)),"rate_v_max":float(np.max(rate)),
            "initial_feedback_v":float(fb[0]),"final_feedback_v":float(fb[-1]),
            "forced_range_max_error_v":error,"raw_points":len(t)}


def measure(directory,model_path):
    topology(directory);model=translate_linear_poly(model_bytes(model_path,TL074_SHA))
    rows=[]
    for rail,fraction,load in itertools.product(RAILS,FRACTIONS,LOADS):
        row={"diagnostic_rail_v":rail,"resistance_fraction":fraction,"square_load_ohm":load,
             "observed":False,"one_transition_each_ramp":False}
        try:
            p=subprocess.run([sys.executable,"-m","scripts.check_len_lfo_analog_comparator","--worker"],
                 input=json.dumps(deck(model,rail,fraction,load)),text=True,capture_output=True,cwd=ROOT,check=True,timeout=45)
            r=json.loads(p.stdout);rise=r["rising_crossings"];fall=r["falling_crossings"]
            valid=(len(rise)==len(fall)==1 and RISE_START<=rise[0]["time_s"]<=RISE_END and RISE_END<=fall[0]["time_s"]<=FALL_END)
            row.update(observed=True,one_transition_each_ramp=valid,**r)
        except (OSError,ValueError,subprocess.SubprocessError) as e:
            row["refusal"]=type(e).__name__
        rows.append(row)
    return {"scope":"actual_forced_translated_TL074_comparator_switching_diagnostic_only",
            "selected_model_sha256":TL074_SHA,"forced_range_v":[-8,8,-8],
            "rise_start_s":RISE_START,"rise_end_s":RISE_END,"fall_end_s":FALL_END,
            "rows":rows,"actual_original_vendor_model_qualified":False,
            "actual_comparator_qualified":False,"oscillation_qualified":False,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path);p.add_argument("--tl074",type=Path);p.add_argument("--worker",action="store_true");a=p.parse_args()
    if a.worker:print(json.dumps(worker(json.load(sys.stdin)),allow_nan=False))
    elif a.directory and a.tl074:print(json.dumps(measure(a.directory,a.tl074),sort_keys=True,separators=(",",":"),allow_nan=False))
    else:p.error("Require pinned source and TL074 model.")
