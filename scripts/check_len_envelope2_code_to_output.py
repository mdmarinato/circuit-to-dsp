"""Bridge actual original host SPI code words into isolated translated TL072.

An explicit ideal nominal DAC drive, conditional 20 kHz update interval and
1 ns authored code-step ramp are a diagnostic, not actual DAC or AVR timing.
"""
import argparse,itertools,json,math,sys,subprocess
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_len_envelope2_spi import run,pinned,TABLES,reference,inventory,FRESH
from scripts.check_len_envelope2_tl072_output import deck,VARIANTS,LOADS
from scripts.check_len_adder_signal_reference import model_bytes,TL072_SHA
from scripts.check_len_buff_mult_tl074 import translate_linear_poly
from circuit2dsp.spice_runtime import load_spice
DT=50e-6
RAMP=1e-9
LIMIT=.03
SCENARIOS=("edge_fast_zero_sustain","edge_fast_max_sustain")
PRIOR_SHA="e9621bee38344639bb16f32ab99ec22c4226da5628fb84f57d6dec5cc9f5a1ee"

def source(model,r,c,load,values):
    pts=[(0,values[0]*.001)]
    for i,v in enumerate(values[1:],1):
        pts.extend([(i*DT,values[i-1]*.001),(i*DT+RAMP,v*.001)])
    pts.append((len(values)*DT,values[-1]*.001))
    wave="PWL("+" ".join(f"{t:.17g} {v:.17g}" for t,v in pts)+")"
    return deck(model,r,c,load,12).replace(".netlist","Isolated code-to-output transient",1).replace("Vdrive dac 0 AC 1","Vdrive dac 0 "+wave)

def ideal(values,r,c,load):
    tau=r*c;y=values[0]*.001;last=y;out=[]
    for v in values:
        x=v*.001;slope=(x-last)/RAMP
        # Stable ramp update via expm1: y+(x0-y)(1-exp(-d/tau))+m*(d-tau*(1-exp(-d/tau))).
        k=-math.expm1(-RAMP/tau);y=y+(last-y)*k+slope*(RAMP-tau*k)
        mid=x+(y-x)*math.exp(-(DT/2-RAMP)/tau)
        y=x+(y-x)*math.exp(-(DT-RAMP)/tau)
        out.append(mid*2*load/(load+51));last=x
    return np.asarray(out)

def worker(source,frames):
    lib=load_spice();lib.ngSpice_Init(*([None]*7))
    def cmd(s):
        if lib.ngSpice_Command(s.encode()):raise RuntimeError("Transient refused.")
    with TemporaryDirectory() as tmp:
        p=Path(tmp);(p/"tran.cir").write_text(source);out=p/"out.txt"
        cmd(f"source {p/'tran.cir'}");cmd("set numdgt=16");cmd("unset wr_singlescale")
        cmd(f"tran {DT/100:.17g} {frames*DT:.17g} 0 {DT/100:.17g}")
        cmd(f"wrdata {out} v(dac) v(output)")
        data=np.loadtxt(out)
    t=data[:,0]
    if data.ndim!=2 or data.shape[1]!=4 or not np.isfinite(data).all() or not np.all(np.diff(t)>0) or t[-1]<frames*DT-1e-10:
        raise ValueError("Incomplete transient time grid.")
    sample_times=(np.arange(frames)+.5)*DT
    values=np.stack([np.interp(sample_times,t,data[:,i]) for i in (1,3)],axis=1)
    return {"values":values.tolist(),"raw_points":len(t),"trace_sha256":sha256(data.astype("<f8").tobytes()).hexdigest()}

def measure(directory,model_path):
    raw=(ROOT/"database/source-revision-audits/len-envelope2-spi-457.json").read_bytes()
    if sha256(raw).hexdigest()!=PRIOR_SHA:raise ValueError("Exact SPI receipt changed.")
    prior=json.loads(raw);files=pinned(directory);tables=inventory(files[TABLES]);model=translate_linear_poly(model_bytes(model_path,TL072_SHA));rows=[]
    for name in SCENARIOS:
        events=FRESH[name];actual,bound=run(files,events);expected=reference(events,tables)
        if bound!=next(v["bound_execution"] for v in prior["rows"] if v["scenario"]==name):raise ValueError("Actual original SPI trace transport changed.")
        codepairs=[(v[1]&0xfff,v[3]&0xfff) for v in actual]
        if codepairs!=expected:raise ValueError("Actual SPI values differ from independent firmware reference.")
        for interp,load,lane in itertools.product(VARIANTS,LOADS,(0,1)):
            vals=[p[lane] for p in codepairs];r,c=VARIANTS[interp]
            q=subprocess.run([sys.executable,"-m","scripts.check_len_envelope2_code_to_output","--worker"],
                             input=json.dumps({"source":source(model,r,c,load,vals),"frames":len(vals)}),
                             text=True,capture_output=True,cwd=ROOT,check=True,timeout=60)
            observed=json.loads(q.stdout);data=np.asarray(observed["values"])
            input_err=float(np.max(abs(data[:,0]-np.asarray(vals)*.001)));ref=ideal([p[lane] for p in expected],r,c,load)
            err=float(np.max(abs(data[:,1]-ref)))
            rows.append({"scenario":name,"lane":lane,"DAC_channel":"BA"[lane],"interpretation":interp,"load_ohm":load,
                         "frames":len(vals),"input_max_error_v":input_err,"output_max_ideal_error_v":err,"pass":input_err<=1e-8 and err<=LIMIT,
                         "actual_trace_sha256":observed["trace_sha256"],"raw_points":observed["raw_points"]})
    return {"scope":"actual_extracted_host_SPI_to_ideal_DAC_drive_translated_TL072_isolated_transient",
            "prior_SPI_sha256":PRIOR_SHA,"model_sha256":TL072_SHA,"conditional_tick_s":DT,"authored_ramp_s":RAMP,
            "sample_position":"midpoint","limit_v":LIMIT,"rows":rows,"output_comparisons":sum(v["frames"] for v in rows),
            "actual_DAC_timing_qualified":False,"actual_AVR_timing_qualified":False,"installed_parts_verified":False,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path);p.add_argument("--tl072",type=Path);p.add_argument("--worker",action="store_true");a=p.parse_args()
    if a.worker:print(json.dumps(worker(**json.load(sys.stdin)),allow_nan=False))
    elif a.directory and a.tl072:print(json.dumps(measure(a.directory,a.tl072),sort_keys=True,separators=(",",":"),allow_nan=False))
    else:p.error("Require pinned original source and macro.")
