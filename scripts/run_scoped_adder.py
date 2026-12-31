"""Bounded CSV input/output runner for the exact scoped Adder reference.

Compile trusted repository source, never an executable from an uploaded
bundle. No implicit channel mixing, resampling or input normalization.
"""
import argparse
import csv
from hashlib import sha256
import io
import json
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.export_scoped_adder import select,qualify_compiler,BASE,FACTOR
from scripts.check_len_adder_host import native_render
from scripts.check_native_polyphase_host import native_executable

INPUT_HEADER=tuple(f"in{i}" for i in range(1,7))
OUTPUT_HEADER=("out1","out2")
MAX_FRAMES=65536
MAX_ABS_V=.1
MAX_BYTES=8*1024**2
NUMBER=re.compile(r"[-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][-+]?\d+)?")


def parse_input(data,rate):
    if type(rate) is not int or rate!=BASE:raise ValueError("Explicit 48000 Hz input required; no hidden resampling.")
    if not isinstance(data,bytes) or not data or len(data)>MAX_BYTES:raise ValueError("Input exceeds bounded CSV size.")
    try:
        reader=csv.reader(io.StringIO(data.decode("ascii"),newline=""),strict=True)
        if tuple(next(reader,()))!=INPUT_HEADER:raise ValueError("Require exact six-channel header in1,...,in6.")
        rows=[]
        for row in reader:
            if len(rows)>=MAX_FRAMES or len(row)!=6 or any(not NUMBER.fullmatch(v) for v in row):
                raise ValueError("Invalid, missing or excessive six-channel frames.")
            rows.append([float(v) for v in row])
    except (UnicodeDecodeError,csv.Error,OverflowError) as e:raise ValueError("Malformed ASCII numeric CSV.") from e
    if not rows:raise ValueError("Require at least one complete frame.")
    x=np.asarray(rows,dtype=np.float64)
    if not np.isfinite(x).all() or np.max(abs(x))>MAX_ABS_V:
        raise ValueError("Input outside explicit ±0.1 V small-signal runner bound.")
    return x


def run(rail,boundary,rate,input_path,destination):
    destination=Path(destination).absolute()
    if destination.exists() or destination.is_symlink():raise ValueError("Use a new destination.")
    p=Path(input_path)
    if p.is_symlink() or not p.is_file() or p.stat().st_size>MAX_BYTES:
        raise ValueError("Require bounded regular input CSV.")
    data=p.read_bytes();x=parse_input(data,rate)
    source,host,expected,witness=select(rail,boundary)
    with native_executable(source,BASE*FACTOR,harness=host) as (exe,actual):
        qualification=qualify_compiler(exe,actual,expected,rail,boundary)
        output=native_render(exe,x)
    if output.shape!=(len(x),2) or not np.isfinite(output).all():raise ValueError("Invalid actual output shape.")
    s=io.StringIO(newline="");w=csv.writer(s,lineterminator="\n");w.writerow(OUTPUT_HEADER)
    w.writerows((format(a,".17g"),format(b,".17g")) for a,b in output)
    result=s.getvalue().encode("ascii")
    report={"schema_version":1,"profile":"len-popp-precision-adder-scoped-causal-reference",
            "status":"scoped_reference","input_sha256":sha256(data).hexdigest(),"output_sha256":sha256(result).hexdigest(),
            "input_frames":len(x),"output_frames":len(output),"sample_rate_hz":BASE,"latency_samples":64,
            "input_channels":list(INPUT_HEADER),"output_channels":list(OUTPUT_HEADER),
            "peak_input_v":float(np.max(abs(x))),"peak_output_v":float(np.max(abs(output))),
            "input_bound_v":MAX_ABS_V,"rail_v":rail,"source_load_ohm":list(boundary),
            "host_identity":actual,"original_host_identity":expected,"compiler_qualification":qualification,"script_scope":"fixed small-signal reference; arbitrary waveform not independently certified",
            "source_completeness":"partial","whole_circuit_DSP_qualified":False,"plugin_qualified":False,"physical_fidelity":"not_run"}
    destination.parent.mkdir(parents=True,exist_ok=True)
    with TemporaryDirectory(prefix=".adder-run-",dir=destination.parent) as tmp:
        stage=Path(tmp)/"bundle";stage.mkdir()
        (stage/"output.csv").write_bytes(result)
        (stage/"report.json").write_text(json.dumps(report,indent=2,allow_nan=False)+"\n")
        if destination.exists() or destination.is_symlink():raise ValueError("Destination appeared.")
        stage.rename(destination)
    return report


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--rail",type=int,required=True)
    p.add_argument("--boundary",nargs=3,type=int,required=True);p.add_argument("--rate",type=int,required=True)
    p.add_argument("--input",type=Path,required=True);p.add_argument("--out",type=Path,required=True)
    a=p.parse_args();print(json.dumps(run(a.rail,tuple(a.boundary),a.rate,a.input,a.out),indent=2,allow_nan=False))
