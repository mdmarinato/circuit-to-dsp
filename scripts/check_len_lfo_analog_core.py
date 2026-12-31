"""Actual closed-loop *isolated* translated dual-TL074 LFO core experiment.

The exact comparator and timing integrator are connected with fixed resistance
splits, a selected ideal conducting range contact, exact C3, and explicit
square output load. Original BJT sine shaper input, LED and power/shared
package are omitted, no substitute fitted or inferred. Both natural DC
operating-point startup and explicit perturbed UIC are retained; no hardware
or complete original oscillator qualification.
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

RAILS=(12,15)
FRACTIONS=(.1,.5,.9)
CAPS=(10e-9,470e-9)
STARTUP=("natural_dc_op","perturbed_uic")
LOAD=100000
PERIODS=8
SPREAD_LIMIT=.01


def ideal_period(fraction,cap):
    # Conditional rail-limited ideal algebra only: symmetric +/- rails,
    # comparator threshold difference Vsat, rate attenuation with 300k
    # virtual-ground timing load, C3 transient effects omitted.
    top=100000*(1-fraction);bottom=220+100000*fraction
    load=1/(1/bottom+1/300000)
    ratio=load/(top+load)
    return 600000*cap/ratio


def deck(model,rail,fraction,cap,startup):
    if rail not in RAILS or fraction not in FRACTIONS or cap not in CAPS or startup not in STARTUP:
        raise ValueError("Unreviewed isolated core boundary.")
    top=100000*(1-fraction);bottom=220+100000*fraction
    ic=" IC=0.01" if startup=="perturbed_uic" else ""
    return ("Isolated translated original LFO core\n"
          f"Vplus vp 0 {rail}\nVminus vn 0 {-rail}\n"
          "R2 rang sum1 100k\nR3 vp sum1 4.7meg\nR4 fb sum1 200k\nC3 fb sum1 47p\n"
          f"Rtop fb rate {top:.17g}\nRbottom rate 0 {bottom:.17g}\nRtiming rate sum2 300k\n"
          f"Ctiming sum2 rang {cap:.17g}{ic}\nR5 fb square 11k\nR6 square 0 10k\nRload square 0 {LOAD}\n"
          "Xcomp sum1 0 vp vn fb TL074\nXint 0 sum2 vp vn rang TL074\n"+model+"\n.end\n")


def worker(text,period,startup):
    if not math.isfinite(period) or period<=0 or startup not in STARTUP:raise ValueError("Invalid isolated core request.")
    lib=load_spice();lib.ngSpice_Init(*([None]*7))
    def command(s):
        if lib.ngSpice_Command(s.encode()):raise RuntimeError("ngspice command refused.")
    with TemporaryDirectory() as tmp:
        path=Path(tmp)/"core.cir";path.write_text(text);out=Path(tmp)/"trace.txt"
        command(f"source {path}");command("unset wr_singlescale");command("set numdgt=16")
        stop=period*PERIODS;step=period/2000
        command(f"tran {step:.17g} {stop:.17g} 0 {step:.17g}"+(" uic" if startup=="perturbed_uic" else ""))
        command(f"wrdata {out} v(fb) v(rang) v(square)")
        actual=np.loadtxt(out)
    if actual.ndim!=2 or actual.shape[1]!=6 or not np.isfinite(actual).all():raise ValueError("Incomplete actual core trace.")
    t=actual[:,0];fb=actual[:,1];rang=actual[:,3];square=actual[:,5]
    if not np.all(np.diff(t)>0) or t[-1]<stop-1e-9:raise ValueError("Incomplete core time grid.")
    # Predeclared positive-going crossings through +1V following an actual
    # negative excursion below -1V, not a guessed periodicity from samples.
    rises=[];armed=False
    for i in range(1,len(t)):
        if fb[i-1]<-1:armed=True
        if armed and fb[i-1]<1<=fb[i]:
            q=(1-fb[i-1])/(fb[i]-fb[i-1]);rises.append(float(t[i-1]+q*(t[i]-t[i-1])));armed=False
    intervals=np.diff(rises)
    tail=intervals[-3:]
    median=float(np.median(tail)) if len(tail)==3 else None
    spread=float(np.ptp(tail)/median) if median is not None and median>0 else None
    return {"raw_points":len(t),"duration_s":float(t[-1]),"positive_crossings_s":rises,
            "tail_periods_s":tail.tolist(),"median_period_s":median,"relative_period_spread":spread,
            "periodic_trace_observed":bool(spread is not None and spread<=SPREAD_LIMIT),
            "feedback_min_v":float(np.min(fb)),"feedback_max_v":float(np.max(fb)),
            "range_min_v":float(np.min(rang)),"range_max_v":float(np.max(rang)),
            "square_min_v":float(np.min(square)),"square_max_v":float(np.max(square))}


def measure(directory,model_path):
    topology(directory);model=translate_linear_poly(model_bytes(model_path,TL074_SHA))
    rows=[]
    for rail,fraction,cap,startup in itertools.product(RAILS,FRACTIONS,CAPS,STARTUP):
        period=ideal_period(fraction,cap)
        row={"diagnostic_rail_v":rail,"resistance_fraction":fraction,"capacitor_f":cap,
             "startup":startup,"conditional_ideal_period_s":period,"observed":False,"periodic_trace_observed":False}
        try:
            p=subprocess.run([sys.executable,"-m","scripts.check_len_lfo_analog_core","--worker"],
                input=json.dumps({"text":deck(model,rail,fraction,cap,startup),"period":period,"startup":startup}),
                text=True,capture_output=True,cwd=ROOT,check=True,timeout=60)
            r=json.loads(p.stdout);row.update(observed=True,**r)
        except (OSError,ValueError,subprocess.SubprocessError) as e:
            row["refusal"]=type(e).__name__
        rows.append(row)
    return {"scope":"actual_isolated_translated_closed_loop_LFO_core_not_original_device","selected_model_sha256":TL074_SHA,
            "square_load_ohm":LOAD,"max_conditional_ideal_periods":PERIODS,"relative_tail_period_spread_limit":SPREAD_LIMIT,
            "rows":rows,"original_bidirectional_sine_shaper_loading_included":False,"led_loading_included":False,
            "actual_original_vendor_model_qualified":False,"actual_device_startup_qualified":False,
            "oscillation_qualified":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path);p.add_argument("--tl074",type=Path);p.add_argument("--worker",action="store_true");a=p.parse_args()
    if a.worker:print(json.dumps(worker(**json.load(sys.stdin)),allow_nan=False))
    elif a.directory and a.tl074:print(json.dumps(measure(a.directory,a.tl074),sort_keys=True,separators=(",",":"),allow_nan=False))
    else:p.error("Require pinned source and exact TL074 model.")
