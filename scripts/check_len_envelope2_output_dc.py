"""All nominal 12-bit ideal DAC voltage codes through isolated translated TL072.

The ideal DAC code voltage is Datasheet equation 4-1, not physical MCP4822
behavior. Both contradictory RC labels and explicit loads/rails stay separate.
"""
import argparse,itertools,json,sys,subprocess
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_len_envelope2_tl072_output import VARIANTS,LOADS,RAILS,deck
from scripts.check_len_adder_signal_reference import model_bytes,TL072_SHA
from scripts.check_len_buff_mult_tl074 import translate_linear_poly
from scripts.check_len_envelope2_output import measure as source_review
from circuit2dsp.spice_runtime import load_spice

LIMIT=.01
GRID_LIMIT=1e-9

def worker(source):
    lib=load_spice();lib.ngSpice_Init(*([None]*7))
    def cmd(s):
        if lib.ngSpice_Command(s.encode()):raise RuntimeError("DC sweep refused: "+s.split()[0])
    with TemporaryDirectory() as tmp:
        p=Path(tmp);(p/"dc.cir").write_text(source);out=p/"out.txt"
        cmd(f"source {p/'dc.cir'}");cmd("set numdgt=16");cmd("unset wr_singlescale")
        cmd("dc vdrive 0 4.095 0.001");cmd(f"wrdata {out} v(dac) v(plus) v(output)")
        data=np.loadtxt(out)
    if data.shape!=(4096,6) or not np.isfinite(data).all():raise ValueError("Incomplete 12-bit code grid.")
    if not np.all(data[:,::2]==data[:,0,None]):raise ValueError("Different DC grids.")
    return {"trace_sha256":sha256(data.astype("<f8").tobytes()).hexdigest(),"values":data[:,1::2].tolist()}

def measure(directory,model_path):
    source_review(directory);model=translate_linear_poly(model_bytes(model_path,TL072_SHA));rows=[]
    for name,load,rail in itertools.product(VARIANTS,LOADS,RAILS):
        source=deck(model,*VARIANTS[name],load,rail).replace(".netlist","Isolated translated TL072 DC code sweep",1).replace("Vdrive dac 0 AC 1","Vdrive dac 0 DC 0")
        q=subprocess.run([sys.executable,"-m","scripts.check_len_envelope2_output_dc","--worker"],input=json.dumps(source),text=True,capture_output=True,cwd=ROOT,check=True,timeout=60)
        result=json.loads(q.stdout);data=np.asarray(result["values"]);nominal=np.arange(4096)*.001
        target=2*nominal*load/(load+51);grid_error=float(np.max(abs(data[:,0]-nominal)))
        errors=data[:,2]-target;maxerr=float(np.max(abs(errors)));delta=np.diff(data[:,2])
        rows.append({"interpretation":name,"load_ohm":load,"rail_v":rail,"codes":len(data),
                     "trace_sha256":result["trace_sha256"],"grid_max_error_v":grid_error,
                     "output_zero_v":float(data[0,2]),"output_full_scale_v":float(data[-1,2]),"max_ideal_error_v":maxerr,
                     "min_output_step_v":float(np.min(delta)),"max_output_step_v":float(np.max(delta)),
                     "nonincreasing_steps":int(np.sum(delta<=0)),
                     "pass":grid_error<=GRID_LIMIT and maxerr<=LIMIT and bool(np.all(delta>0))})
    return {"scope":"actual_isolated_translated_TL072_DC_ideal_DAC_nominal_code_grid","model_sha256":TL072_SHA,
            "limit_v":LIMIT,"grid_limit_v":GRID_LIMIT,"rows":rows,"code_observations":sum(v["codes"] for v in rows),
            "DAC_actual_transfer_measured":False,"installed_parts_verified":False,"physical_fidelity":"not_run","whole_circuit_DSP_qualified":False}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path);p.add_argument("--tl072",type=Path);p.add_argument("--worker",action="store_true");a=p.parse_args()
    if a.worker:print(json.dumps(worker(json.load(sys.stdin)),allow_nan=False))
    elif a.directory and a.tl072:print(json.dumps(measure(a.directory,a.tl072),sort_keys=True,separators=(",",":"),allow_nan=False))
    else:p.error("Require pinned source and macro.")
