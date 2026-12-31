"""Simultaneous four-current transient forced output normal bench.

Original isolated translated TL074 stages and ideal normal contacts; four
authored sine probes, not audio music or SSI2164 gain. Independent analytic
steady-state ideal superposition, actual transient ngspice observations.
"""
import argparse,json,sys,subprocess
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_len_vca4_output_normals import deck,reference,audit,CURRENT
from scripts.check_len_vca4_topology import measure as topology
from scripts.check_len_adder_signal_reference import model_bytes,TL074_SHA
from scripts.check_len_buff_mult_tl074 import translate_linear_poly
from circuit2dsp.spice_runtime import load_spice
FREQS=(173.,613.,1301.,1999.)
MASKS=((False,False,False),(True,False,True),(True,True,True))
RATE=96000
DURATION=.1
START=.05
LIMIT=.03

def transient_deck(model,mask):
    s=deck(model,mask,1).replace(".netlist","Original quad VCA forced-current transient",1)
    for ch,f in enumerate(FREQS,1):
        marker=f"I{ch} 0 current{ch} AC {CURRENT if ch==1 else 0:.17g}"
        if s.count(marker)!=1:raise ValueError("Original independent current source seam differs.")
        s=s.replace(marker,f"I{ch} 0 current{ch} SIN(0 {CURRENT:.17g} {f:.17g})")
    return s

def ideal(mask,times):
    out=np.zeros((len(times),4))
    for drive,f in enumerate(FREQS,1):
        h=np.asarray(reference(mask,drive,f))
        out+=np.imag(np.exp(2j*np.pi*f*np.asarray(times))[:,None]*h[None,:])
    return out

def worker(source):
    lib=load_spice();lib.ngSpice_Init(*([None]*7))
    def cmd(s):
        if lib.ngSpice_Command(s.encode()):raise RuntimeError("Transient refused.")
    with TemporaryDirectory() as tmp:
        p=Path(tmp);(p/"tran.cir").write_text(source);out=p/"out.txt"
        cmd(f"source {p/'tran.cir'}");cmd("set numdgt=16");cmd("unset wr_singlescale")
        cmd(f"tran {1/RATE/2:.17g} {DURATION:.17g} 0 {1/RATE/2:.17g}")
        cmd(f"wrdata {out} v(out1) v(out2) v(out3) v(out4)")
        a=np.loadtxt(out)
    t=a[:,0]
    if a.ndim!=2 or a.shape[1]!=8 or not np.isfinite(a).all() or not np.all(np.diff(t)>0) or t[-1]<DURATION-1e-10:
        raise ValueError("Incomplete transient grid.")
    times=np.arange(round(START*RATE),round(DURATION*RATE))/RATE
    values=np.stack([np.interp(times,t,a[:,i]) for i in (1,3,5,7)],axis=1)
    return {"values":values.tolist(),"raw_points":len(t),"raw_trace_sha256":sha256(a.astype("<f8").tobytes()).hexdigest()}

def measure(directory,model_path):
    audit(topology(directory));model=translate_linear_poly(model_bytes(model_path,TL074_SHA));rows=[]
    times=np.arange(round(START*RATE),round(DURATION*RATE))/RATE
    for mask in MASKS:
        r=subprocess.run([sys.executable,"-m","scripts.check_len_vca4_output_transient","--worker"],
                         input=json.dumps(transient_deck(model,mask)),text=True,capture_output=True,cwd=ROOT,check=True,timeout=90)
        observed=json.loads(r.stdout);data=np.asarray(observed["values"]);want=ideal(mask,times)
        if data.shape!=want.shape:raise ValueError("Exact sample grid differs.")
        err=np.max(abs(data-want),axis=0)
        wrong=ideal(tuple(not v for v in mask),times)
        rows.append({"ideal_normal_closed":mask,"frames":len(times),"max_absolute_error_v":err.tolist(),
            "peak_actual_v":np.max(abs(data),axis=0).tolist(),"all_channels_pass":bool(np.all(err<=LIMIT)),
            "opposite_mask_max_error_v":float(np.max(abs(data-wrong))),"opposite_mask_refused":bool(np.max(abs(data-wrong))>LIMIT),
            "actual_trace_sha256":observed["raw_trace_sha256"],"raw_points":observed["raw_points"]})
    return {"scope":"actual_isolated_quad_VCA_output_simultaneous_current_transient_only","model_sha256":TL074_SHA,"freq_hz":FREQS,
        "current_amplitude_A":CURRENT,"sample_rate_hz":RATE,"observation_start_s":START,"duration_s":DURATION,"limit_v":LIMIT,
        "rows":rows,"sample_lane_comparisons":len(rows)*len(times)*4,
        "actual_SSI2164_gain_qualified":False,"actual_jack_contacts_qualified":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path);p.add_argument("--tl074",type=Path);p.add_argument("--worker",action="store_true");a=p.parse_args()
    if a.worker:print(json.dumps(worker(json.load(sys.stdin)),allow_nan=False))
    elif a.directory and a.tl074:print(json.dumps(measure(a.directory,a.tl074),sort_keys=True,separators=(",",":"),allow_nan=False))
    else:p.error("Require pinned source and TL074 macro.")
