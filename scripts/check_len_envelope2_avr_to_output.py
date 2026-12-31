"""Replay observed nonuniform AVR LDAC callbacks into ideal DAC and isolated TL072.

The 1 ns ramp and nominal 1 mV/code are authored diagnostic inputs. No
actual MCP4822 electrical timing, hardware output or complete DSP claim.
"""
import argparse
from hashlib import sha256
import itertools
import json
import math
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import numpy as np

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_len_envelope2_avr_active import measure_trace
from scripts.check_len_envelope2_avr_holdout import DRIVES,MV,CURVES
from scripts.check_len_envelope2_intake import pinned
from scripts.check_len_envelope2_tables import inventory,TABLES
from scripts.check_len_envelope2_tl072_output import deck,VARIANTS,LOADS
from scripts.check_len_adder_signal_reference import model_bytes,TL072_SHA
from scripts.check_len_buff_mult_tl074 import translate_linear_poly
from circuit2dsp.spice_runtime import load_spice

TRACE_SHA="9b98c58324286a86cf7321cc2e8d082488e7b4eced0bf8fdadcb27732bc5e334"
CLOCK=16000000
DT=50e-6
RAMP=1e-9
LIMIT=.03


def latch_frames(raw):
    rows=[];active=None;latched=None
    for line in raw.decode().splitlines():
        r=line.split(",")
        if r[0]=="running":
            _,tick,v,p=r
            if v=="1":
                if active is not None:raise ValueError("Unexpected timer overlap")
                active=[];latched=None
            elif active is not None:
                if latched is None or len(active)!=4:raise ValueError("Missing complete latch frame")
                a,b,c,d=active
                if a&0xf0!=0x90 or c&0xf0!=0x10:raise ValueError("Unexpected DAC command roles")
                rows.append((latched,(a&15)*256+b,(c&15)*256+d))
                active=None
        elif r[0]=="spi" and active is not None:active.append(int(r[2]))
        elif r[0]=="ldac" and active is not None and r[2]=="0":
            if len(active)!=4 or latched is not None:raise ValueError("Unexpected LDAC ordering")
            latched=int(r[1])
    if active is not None or len(rows)!=4991 or any(b[0]<=a[0] for a,b in zip(rows,rows[1:])):
        raise ValueError("Incomplete or nonmonotone latch frames")
    inds=[i for i,r in enumerate(rows) if any(r[1:])]
    lo,hi=inds[0]-16,inds[-1]+16
    chosen=rows[lo:hi+1]
    if lo<0 or hi>=len(rows) or any(chosen[0][1:]+chosen[-1][1:]):
        raise ValueError("Missing idle guard around active region")
    start=chosen[0][0]
    return lo,hi,np.asarray([(t-start,a,b) for t,a,b in chosen],dtype=np.int64)


def source(model,r,c,load,times,values):
    pts=[(0,values[0]*.001)]
    for t,a,b in zip(times[1:],values,values[1:]):
        pts.extend([(t,a*.001),(t+RAMP,b*.001)])
    pts.append((times[-1]+DT,values[-1]*.001))
    wave="PWL("+" ".join(f"{t:.17g} {v:.17g}" for t,v in pts)+")"
    return deck(model,r,c,load,12).replace(".netlist","Isolated AVR observed latch replay",1).replace("Vdrive dac 0 AC 1","Vdrive dac 0 "+wave)


def ideal(times,values,queries,r,c,load):
    """Exact first-order independent ramp and hold propagation at query times."""
    tau=r*c;v=np.asarray(values,dtype=float)*.001
    starts=np.asarray(times,dtype=float)
    ends=np.empty(len(v));ends[0]=v[0]
    for i in range(1,len(v)):
        initial=v[i-1]+(ends[i-1]-v[i-1])*math.exp(-(starts[i]-starts[i-1]-(RAMP if i>1 else 0))/tau)
        k=-math.expm1(-RAMP/tau)
        ends[i]=initial+(v[i-1]-initial)*k+(v[i]-v[i-1])/RAMP*(RAMP-tau*k)
    out=[]
    for q in queries:
        i=int(np.searchsorted(starts,q,side="right")-1)
        if i<0:raise ValueError("Query before first latch")
        d=q-starts[i]
        if i and d<RAMP:
            # This authored ramp is explicit even when a nominal-grid query lands in it.
            y0=v[i-1]+(ends[i-1]-v[i-1])*math.exp(-(starts[i]-starts[i-1]-(RAMP if i>1 else 0))/tau)
            k=-math.expm1(-d/tau)
            y=y0+(v[i-1]-y0)*k+(v[i]-v[i-1])/RAMP*(d-tau*k)
        else:y=v[i]+(ends[i]-v[i])*math.exp(-(d-(RAMP if i else 0))/tau)
        out.append(y*2*load/(load+51))
    return np.asarray(out)


def worker(source,queries,last):
    lib=load_spice();lib.ngSpice_Init(*([None]*7))
    def cmd(s):
        if lib.ngSpice_Command(s.encode()):raise RuntimeError("Transient refused")
    with TemporaryDirectory() as tmp:
        p=Path(tmp);(p/"tran.cir").write_text(source);out=p/"out.txt"
        cmd(f"source {p/'tran.cir'}");cmd("set numdgt=16");cmd("unset wr_singlescale")
        cmd(f"tran {DT/100:.17g} {last:.17g} 0 {DT/100:.17g}")
        cmd(f"wrdata {out} v(dac) v(output)")
        data=np.loadtxt(out)
    t=data[:,0]
    if data.ndim!=2 or data.shape[1]!=4 or not np.isfinite(data).all() or not np.all(np.diff(t)>0) or t[-1]<last-1e-10:
        raise ValueError("Incomplete transient time grid")
    vals=np.stack([np.interp(queries,t,data[:,i]) for i in (1,3)],axis=1)
    return {"values":vals.tolist(),"raw_points":len(t),"trace_sha256":sha256(data.astype("<f8").tobytes()).hexdigest()}


def measure(directory,model_path,trace):
    raw=trace.read_bytes()
    if sha256(raw).hexdigest()!=TRACE_SHA:raise ValueError("Exact CP503 observed trace differs")
    tables=inventory(pinned(directory)[TABLES])
    prior=measure_trace(raw,tables,drives_expected=DRIVES,millivolts=MV,curves=CURVES,details=True)
    lo,hi,events=latch_frames(raw)
    times=events[:,0]/CLOCK
    nominal=np.arange(len(times))*DT
    queries=(times[:-1]+times[1:])/2
    model=translate_linear_poly(model_bytes(model_path,TL072_SHA));rows=[]
    for name,load,lane in itertools.product(VARIANTS,LOADS,(0,1)):
        r,c=VARIANTS[name];values=events[:,lane+1]
        q=subprocess.run([sys.executable,"-m","scripts.check_len_envelope2_avr_to_output","--worker"],
                         input=json.dumps({"source":source(model,r,c,load,times,values),"queries":queries.tolist(),"last":float(times[-1]+DT)}),
                         text=True,capture_output=True,cwd=ROOT,check=True,timeout=120)
        obs=json.loads(q.stdout);data=np.asarray(obs["values"])
        expected=ideal(times,values,queries,r,c,load)
        uniform=ideal(nominal,values,queries,r,c,load)
        err=abs(data[:,1]-expected);err_in=abs(data[:,0]-values[:-1]*.001)
        rows.append({"interpretation":name,"load_ohm":load,"lane":lane,"DAC_channel":"BA"[lane],
                     "sample_count":len(queries),"input_max_error_v":float(max(err_in)),"output_max_ideal_error_v":float(max(err)),
                     "above_30mV":int(np.sum(err>LIMIT)),"uniform_latch_timing_mutant_max_ideal_difference_v":float(max(abs(expected-uniform))),
                     "actual_trace_sha256":obs["trace_sha256"],"raw_points":obs["raw_points"],
                     "pass":bool(max(err_in)<=1e-8 and max(err)<=LIMIT)})
    return {"scope":"actual_emulated_AVR_nonuniform_LDAC_ideal_DAC_translated_TL072_isolated_transient",
            "original_AVR_trace_sha256":TRACE_SHA,"model_sha256":TL072_SHA,"observed_full_frames":prior["completed_frames"],
            "selected_frame_range_inclusive":[lo,hi],"selected_latch_frames":len(times),
            "observed_latch_interval_cycles_min_max":[int(min(np.diff(events[:,0]))),int(max(np.diff(events[:,0])))],
            "emulated_clock_hz":CLOCK,"authored_ramp_s":RAMP,"ideal_DAC_volts_per_code":.001,
            "sample_position":"midpoint of consecutive observed latch callbacks","limit_v":LIMIT,
            "rows":rows,"output_comparisons":sum(v["sample_count"] for v in rows),
            "cases_passed":sum(v["pass"] for v in rows),"actual_DAC_timing_qualified":False,
            "all_deadlines_qualified":False,"installed_parts_verified":False,"whole_circuit_DSP_qualified":False,
            "physical_fidelity":"not_run"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--directory",type=Path);p.add_argument("--tl072",type=Path);p.add_argument("--trace",type=Path);p.add_argument("--worker",action="store_true")
    a=p.parse_args()
    if a.worker:print(json.dumps(worker(**json.load(sys.stdin)),allow_nan=False))
    elif a.directory and a.tl072 and a.trace:print(json.dumps(measure(a.directory,a.tl072,a.trace),sort_keys=True,separators=(",",":"),allow_nan=False))
    else:p.error("Require pinned source, model and observed trace")
