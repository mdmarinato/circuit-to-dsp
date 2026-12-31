"""Actual emulator word/latch stream through conditional original analog TL074 stage."""
import argparse,json,sys,subprocess
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from circuit2dsp.spice_runtime import load_spice
from scripts.check_len_digilfo_analog_topology import measure as topology
from scripts.check_len_digilfo_dac_codes import decode
from scripts.check_len_digilfo_avr_frames import run,parse,ELF_SHA
from scripts.check_len_digilfo_avr_words import FRAME_SHA
from scripts.check_len_adder_signal_reference import model_bytes,TL074_SHA
from scripts.check_len_buff_mult_tl074 import translate_linear_poly
CLOCK=16000000
N=240
LOAD=100000
TAU=47000*3.3e-9
RAMP=1e-9
STEP=.5e-6
SAMPLE_DELAY=1e-5
LIMIT=.03

def sample_input(frames):
    if len(frames)!=N:raise ValueError("Original sample window differs")
    times=np.asarray([(r["latch_cycle"]-frames[0]["latch_cycle"])/CLOCK for r in frames])
    volts=np.asarray([[decode(w,j+1)[1]/1000 for j,w in enumerate(r["words"])]for r in frames])
    if not np.all(np.diff(times)>SAMPLE_DELAY):raise ValueError("Actual latch intervals do not fit declared observation")
    return times,volts

def deck(model,times,volts):
    rows=["DigiLFO replay actual nominal DAC codes on emulator latch timeline","Vreg v5 0 5","Vplus vp 0 12","Vminus vn 0 -12",
          "R5 v5 refplus 10k","R7 refplus 0 20k","Xreference refplus vref vp vn vref TL074"]
    end=float(times[-1]+SAMPLE_DELAY+STEP)
    for i in range(3):
        points=[(0.,volts[0,i])]
        for j,t in enumerate(times[1:],1):
            points.extend(((float(t),volts[j-1,i]),(float(t+RAMP),volts[j,i])))
        points.append((end,volts[-1,i]))
        seq=" ".join(f"{t:.17g} {v:.17g}"for t,v in points)
        k=i+1
        rows.extend([f"Vdac{k} dac{k} 0 PWL({seq})",f"Rinput{k} dac{k} plus{k} 47k",f"Cfilter{k} plus{k} 0 3.3n",
                     f"Rref{k} vref minus{k} 20k",f"Rfb{k} amp{k} minus{k} 30k",
                     f"Xamp{k} plus{k} minus{k} vp vn amp{k} TL074",f"Rout{k} amp{k} out{k} 1k",f"Rload{k} out{k} 0 {LOAD}"])
    return "\n".join([*rows,model.strip(),".options reltol=1e-6 abstol=1e-12 vntol=1e-8",".end",""]),end

def ideal(times,volts):
    state=volts[0].copy();prior=0.;out=[]
    for i,t in enumerate(times):
        if i:state=volts[i-1]+(state-volts[i-1])*np.exp(-(t-prior)/TAU)
        sampled=volts[i]+(state-volts[i])*np.exp(-SAMPLE_DELAY/TAU)
        out.append((2.5*sampled-5)*LOAD/(LOAD+1000));prior=t
    return np.asarray(out)

def worker(req):
    lib=load_spice();lib.ngSpice_Init(*([None]*7))
    def cmd(x):
        if lib.ngSpice_Command(x.encode()):raise RuntimeError("Actual analog replay command failed")
    with TemporaryDirectory()as tmp:
        p=Path(tmp);(p/"in.cir").write_text(req["deck"]);out=p/"out.txt"
        cmd(f"source {p/'in.cir'}");cmd("set numdgt=16");cmd("unset wr_singlescale")
        cmd(f"tran {STEP:.17g} {req['end']:.17g} 0 {STEP:.17g}")
        cmd(f"wrdata {out} v(out1) v(out2) v(out3)")
        a=np.loadtxt(out)
    if a.ndim!=2 or a.shape[1]!=6 or not np.isfinite(a).all()or not np.all(np.diff(a[:,0])>0)or a[0,0]>0 or a[-1,0]<req["end"]-1e-12:
        raise ValueError("Actual conditional DAC replay trace incomplete")
    if not np.array_equal(a[:,0],a[:,2])or not np.array_equal(a[:,0],a[:,4]):raise ValueError("Trace grids differ")
    times=np.asarray(req["sample_times"])
    return {"out":np.stack([np.interp(times,a[:,0],a[:,i])for i in(1,3,5)],axis=1).tolist(),
            "trace_points":len(a),"trace_sha256":sha256(a.astype("<f8").tobytes()).hexdigest()}

def measure(directory,elf,simavr,tl074):
    topology(directory);orig=model_bytes(tl074,TL074_SHA);model=translate_linear_poly(orig)
    prior=(ROOT/"database/source-revision-audits/len-digilfo-avr-frames-569.json").read_bytes()
    if sha256(prior).hexdigest()!=FRAME_SHA:raise ValueError("Exact source frame receipt differs")
    prior=json.loads(prior);traces=run(elf,simavr);rows=[]
    for mode in (1,2):
        if sha256(traces[mode]).hexdigest()!=prior["observations"][mode]["raw_trace_sha256"]:raise ValueError("Actual replay source differs")
        frames,_,_=parse(traces[mode]);frames=frames[-300:-60];t,v=sample_input(frames)
        if any(x["entry"]["sine"]!=(1 if mode==2 else 0)or x["entry"]["last_cv"]!=1227 for x in frames):raise ValueError("Original settled waveform window differs")
        src,end=deck(model,t,v)
        cmd=[sys.executable,"-m","scripts.check_len_digilfo_dac_to_output","--worker"]
        ret=subprocess.run(cmd,input=json.dumps({"deck":src,"end":end,"sample_times":(t+SAMPLE_DELAY).tolist()}),
                          capture_output=True,text=True,cwd=ROOT,check=True,timeout=90)
        obs=json.loads(ret.stdout);actual=np.asarray(obs["out"]);want=ideal(t,v)
        if actual.shape!=want.shape:raise ValueError("Conditional output sample grid differs")
        e=np.max(abs(actual-want),axis=0);uniform=np.arange(N)*800/CLOCK
        mutant=float(np.max(abs(actual-ideal(t,v[:,::-1]))))
        uniform_diff=float(np.max(abs(want-ideal(uniform,v))))
        rows.append({"scenario":mode,"source_first_latch_cycle":frames[0]["latch_cycle"],"source_last_latch_cycle":frames[-1]["latch_cycle"],
                     "frames":N,"actual_native_trace_sha256":obs["trace_sha256"],"trace_points":obs["trace_points"],
                     "output_lane_max_error_V":e.tolist(),"passes":bool(np.all(e<=LIMIT)),
                     "swapped_lane_error_V":mutant,"uniform_vs_actual_latch_reference_max_difference_V":uniform_diff,
                     "actual_latch_interval_min_max_cycles":[min(np.diff([r["latch_cycle"]for r in frames])).item(),max(np.diff([r["latch_cycle"]for r in frames])).item()]})
    return {"scope":"actual_emulated_DAC_word_latch_stream_nominal_voltage_to_original_TL074_conditional_transient",
            "exact_ELF_sha256":ELF_SHA,"actual_reference_frame_receipt_sha256":FRAME_SHA,"model_sha256":TL074_SHA,
            "source_nominal_voltage_step_ramp_s":RAMP,"sample_after_latch_s":SAMPLE_DELAY,"explicit_output_load_ohm":LOAD,
            "analytical_initial_state_first_nominal_code_steady":True,"limit_V":LIMIT,"rows":rows,
            "total_sample_lane_comparisons":N*3*len(rows),"actual_physical_latch_timing_qualified":False,
            "actual_DAC_voltage_settling_qualified":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for n in ("directory","elf","simavr","tl074"):p.add_argument("--"+n,type=Path)
    p.add_argument("--worker",action="store_true");a=p.parse_args()
    if a.worker:print(json.dumps(worker(json.load(sys.stdin)),allow_nan=False))
    elif a.directory and a.elf and a.simavr and a.tl074:print(json.dumps(measure(a.directory,a.elf,a.simavr,a.tl074),sort_keys=True,separators=(",",":"),allow_nan=False))
    else:p.error("Require exact original directory, executable, simulator and macro")
