"""Actual isolated translated TL074 VCO output stage DC forced-port grid.

Explicit ideal drive and 2.5 V reference, no SSI2131 or SN74HCS74 model.
"""
import argparse,json,sys,subprocess
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_len_vco2131_topology import measure as topology
from scripts.check_len_adder_signal_reference import model_bytes,TL074_SHA
from scripts.check_len_buff_mult_tl074 import translate_linear_poly
from circuit2dsp.spice_runtime import load_spice

CHANNELS=("saw","pulse","triangle","sub")
LOADS=(10000,100000,1000000)
LIMIT=.01


def audit(t):
    q={v["ref"]:v for v in t["ledger"]}
    for part,pins in (("U7",{1:"Net-(U7A--)",2:"Net-(U7A--)",3:"GND",4:"+12V",
        5:"Net-(U7B-+)",6:"Net-(U7B--)",7:"OUT-TRI",8:"OUT-SAW",
        9:"Net-(U7C--)",10:"Net-(U7C-+)",11:"-12V",12:"Net-(U7D-+)",13:"Net-(U7D--)",14:"OUT-PULSE"}),
        ("U6",{8:"OUT-SUB",9:"Net-(U6C--)",10:"Net-(U6C-+)",4:"+12V",11:"-12V"})):
        if q[part]["value"]!="TL074" or q[part]["manufacturer_part"]!="TL074BCN" or any(q[part]["contacts"].get(str(k))!=v for k,v in pins.items()):
            raise ValueError("Exact original TL074 output connection differs.")
    # Topology review already verifies each literal input/feedback/reference/series resistor.
    return True


def deck(model,load):
    lines=["Isolated VCO output DC test","Vnorm norm 0 0","Vref ref 0 2.5","Vplus vp 0 12","Vminus vn 0 -12"]
    for ch in CHANNELS:
        sub=ch=="sub";scale=5 if sub else 2.5
        rin=18000 if sub else 9000
        rref=18000 if sub else 36000
        rg=36000 if sub else 24000
        lines.extend([f"Edrive_{ch} in_{ch} 0 norm 0 {scale}",
                      f"Rin_{ch} in_{ch} minus_{ch} {rin}",
                      f"Rref_{ch} ref plus_{ch} {rref}",
                      f"Rground_{ch} plus_{ch} 0 {rg}",
                      f"Rfb_{ch} amp_{ch} minus_{ch} 36000",
                      f"Xamp_{ch} plus_{ch} minus_{ch} vp vn amp_{ch} TL074",
                      f"Rseries_{ch} amp_{ch} out_{ch} 1000",f"Rload_{ch} out_{ch} 0 {load}"])
    return "\n".join(lines+[model.strip(),".end",""])


def worker(source):
    lib=load_spice();lib.ngSpice_Init(*([None]*7))
    def cmd(s):
        if lib.ngSpice_Command(s.encode()):raise RuntimeError("DC sweep refused.")
    with TemporaryDirectory() as tmp:
        p=Path(tmp);(p/"dc.cir").write_text(source);out=p/"data.txt"
        cmd(f"source {p/'dc.cir'}");cmd("set numdgt=16");cmd("unset wr_singlescale")
        cmd("dc vnorm 0 1 .01")
        cmd(f"wrdata {out} "+" ".join(f"v(out_{ch})" for ch in CHANNELS))
        data=np.loadtxt(out)
    if data.shape!=(101,8) or not np.isfinite(data).all() or not np.all(data[:,::2]==data[:,0,None]) or not np.allclose(data[:,0],np.arange(101)/100,rtol=0,atol=1e-12):
        raise ValueError("Incomplete DC observation grid")
    return {"values":data[:,1::2].tolist(),"trace_sha256":sha256(data.astype("<f8").tobytes()).hexdigest()}


def reference(normalized,load):
    return (5-10*np.asarray(normalized))*load/(load+1000)


def measure(directory,model_path):
    audit(topology(directory));model=translate_linear_poly(model_bytes(model_path,TL074_SHA));rows=[]
    for load in LOADS:
        source=deck(model,load)
        q=subprocess.run([sys.executable,"-m","scripts.check_len_vco2131_output_dc","--worker"],input=json.dumps(source),
                         text=True,capture_output=True,cwd=ROOT,check=True,timeout=60)
        obs=json.loads(q.stdout);data=np.asarray(obs["values"]);want=reference(np.arange(101)/100,load)
        for ch,ys in zip(CHANNELS,data.T):
            err=abs(ys-want);rows.append({"channel":ch,"load_ohm":load,"forced_input_range_V":[0,5 if ch=="sub" else 2.5],
                 "points":len(ys),"max_error_V":float(max(err)),"out_endpoints_V":[float(ys[0]),float(ys[-1])],
                 "nondecreasing_steps":int(sum(np.diff(ys)>=0)),"trace_sha256":obs["trace_sha256"],
                 "pass":bool(max(err)<=LIMIT and np.all(np.diff(ys)<0))})
    altered=deck(model,10000).replace("Rfb_saw amp_saw minus_saw 36000","Rfb_saw amp_saw minus_saw 30000")
    q=subprocess.run([sys.executable,"-m","scripts.check_len_vco2131_output_dc","--worker"],input=json.dumps(altered),
                     text=True,capture_output=True,cwd=ROOT,check=True,timeout=60)
    mutant=json.loads(q.stdout);wrong=float(np.max(abs(np.asarray(mutant["values"])[:,0]-reference(np.arange(101)/100,10000))))
    if wrong<=LIMIT:raise ValueError("Wrong feedback resistor escaped the independent check.")
    return {"scope":"actual_translated_TL074_VCO_output_only_forced_DC","model_sha256":TL074_SHA,
            "forced_reference_v":2.5,"rail_v":12,"limit_v":LIMIT,"rows":rows,"observations":sum(v["points"] for v in rows),
            "passed_cases":sum(v["pass"] for v in rows),"wrong_feedback_negative_control_max_error_V":wrong,"SSI2131_outputs_qualified":False,"SN74HCS74_output_qualified":False,
            "physical_fidelity":"not_run","whole_circuit_DSP_qualified":False}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path);p.add_argument("--tl074",type=Path);p.add_argument("--worker",action="store_true");a=p.parse_args()
    if a.worker:print(json.dumps(worker(json.load(sys.stdin)),allow_nan=False))
    elif a.directory and a.tl074:print(json.dumps(measure(a.directory,a.tl074),sort_keys=True,separators=(",",":"),allow_nan=False))
    else:p.error("Require pinned source and manufacturer macro.")
