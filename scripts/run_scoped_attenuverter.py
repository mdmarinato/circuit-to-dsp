"""Bounded explicit two-input AC-deviation CSV runner, not a whole circuit."""
import argparse
import csv
from hashlib import sha256
import io
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.run_scoped_adder import MAX_FRAMES,MAX_ABS_V,MAX_BYTES,NUMBER
from scripts.export_scoped_attenuverter import select,qualify,BASE,FACTOR
from scripts.check_native_polyphase_host import native_executable
from scripts.check_len_adder_host import native_render

INPUT_HEADER=("in1","in2")
OUTPUT_HEADER=("out1","out2")

def parse_input(data,rate):
    if type(rate) is not int or rate!=BASE:raise ValueError("Explicit 48000 Hz input required; no resampling.")
    if not isinstance(data,bytes) or not data or len(data)>MAX_BYTES:raise ValueError("Require bounded CSV.")
    try:
        reader=csv.reader(io.StringIO(data.decode("ascii"),newline=""),strict=True)
        if tuple(next(reader,()))!=INPUT_HEADER:raise ValueError("Require exact two-channel header in1,in2.")
        rows=[]
        for row in reader:
            if len(rows)>=MAX_FRAMES or len(row)!=2 or any(not NUMBER.fullmatch(v) for v in row):
                raise ValueError("Require complete bounded two-channel numeric frames.")
            rows.append([float(v) for v in row])
    except (UnicodeDecodeError,csv.Error,OverflowError) as exc:raise ValueError("Malformed ASCII numeric CSV.") from exc
    if not rows:raise ValueError("Require at least one complete frame.")
    x=np.asarray(rows,dtype=np.float64)
    if not np.isfinite(x).all() or np.max(abs(x))>MAX_ABS_V:raise ValueError("Input outside ±0.1 V AC-deviation bound.")
    return x

def run(rail,mask,fractions,rate,input_path,destination):
    destination=Path(destination).absolute()
    if destination.exists() or destination.is_symlink():raise ValueError("Use a new destination.")
    p=Path(input_path)
    if p.is_symlink() or not p.is_file() or p.stat().st_size>MAX_BYTES:raise ValueError("Require bounded regular input CSV.")
    data=p.read_bytes();x=parse_input(data,rate)
    profile,host,_=select(rail,mask,fractions)
    with native_executable(profile["source"],BASE*FACTOR,harness=host) as (exe,actual):
        qualification=qualify(exe,actual,profile);output=native_render(exe,x)
    if output.shape!=(len(x),2) or not np.isfinite(output).all():raise ValueError("Invalid actual output.")
    s=io.StringIO(newline="");w=csv.writer(s,lineterminator="\n");w.writerow(OUTPUT_HEADER)
    w.writerows((format(a,".17g"),format(b,".17g")) for a,b in output)
    result=s.getvalue().encode("ascii")
    report={"schema_version":1,"profile":"len-popp-dual-attenuverter-scoped-causal-reference",
            "status":"scoped_reference","input_sha256":sha256(data).hexdigest(),"output_sha256":sha256(result).hexdigest(),
            "input_frames":len(x),"output_frames":len(output),"sample_rate_hz":BASE,"latency_samples":64,
            "input_channels":list(INPUT_HEADER),"output_channels":list(OUTPUT_HEADER),"input_bound_v":MAX_ABS_V,
            "peak_input_v":float(np.max(abs(x))),"peak_output_v":float(np.max(abs(output))),
            "rail_v":rail,"jack_mask_J1_J3_J2":list(mask),"gain_resistance_fractions":list(fractions),
            "external_output_load_ohm":[100000 if mask[2] else None,100000],
            "AC_deviation_only":True,"DC_offset_qualified":False,"host_identity":actual,
            "compiler_qualification":qualification,"script_scope":"fixed AC-deviation small-signal reference; arbitrary waveform not independently certified",
            "source_completeness":"partial","whole_circuit_DSP_qualified":False,"actual_reference_qualified":False,
            "original_vendor_model_qualified":False,"plugin_qualified":False,"physical_fidelity":"not_run"}
    destination.parent.mkdir(parents=True,exist_ok=True)
    with TemporaryDirectory(prefix=".attenuverter-run-",dir=destination.parent) as tmp:
        stage=Path(tmp)/"bundle";stage.mkdir()
        (stage/"output.csv").write_bytes(result)
        (stage/"report.json").write_text(json.dumps(report,indent=2,allow_nan=False)+"\n")
        if destination.exists() or destination.is_symlink():raise ValueError("Destination appeared.")
        stage.rename(destination)
    return report

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--rail",type=int,required=True)
    p.add_argument("--jacks",nargs=3,type=int,choices=(0,1),required=True);p.add_argument("--gain-fractions",nargs=2,type=float,required=True)
    p.add_argument("--rate",type=int,required=True);p.add_argument("--input",type=Path,required=True);p.add_argument("--out",type=Path,required=True)
    a=p.parse_args();print(json.dumps(run(a.rail,tuple(bool(v) for v in a.jacks),tuple(a.gain_fractions),a.rate,a.input,a.out),indent=2,allow_nan=False))
