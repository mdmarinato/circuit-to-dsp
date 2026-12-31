"""Bounded two-input/six-observation file runner for fixed Bus Driver signal."""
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
from scripts.run_scoped_attenuverter import parse_input,INPUT_HEADER,MAX_BYTES,MAX_ABS_V
from scripts.export_scoped_bus_driver import select,metadata,qualify,BASE,FACTOR,OUT_PROBES
from scripts.check_native_polyphase_host import native_executable
from scripts.check_len_buff_mult_host import native_render
from scripts.check_len_bus_driver_host import alias_check

def run(rail,mask,closed,rs,rate,input_path,destination):
    destination=Path(destination).absolute()
    if destination.exists() or destination.is_symlink():raise ValueError("Use a new destination.")
    p=Path(input_path)
    if p.is_symlink() or not p.is_file() or p.stat().st_size>MAX_BYTES:raise ValueError("Require bounded regular input CSV.")
    data=p.read_bytes();x=parse_input(data,rate)
    profile,host,_=select(rail,mask,closed,rs)
    with native_executable(profile["source"],BASE*FACTOR,harness=host) as (exe,actual):
        qualification=qualify(exe,actual,profile);y=native_render(exe,x)
    if y.shape!=(len(x),6) or not np.isfinite(y).all() or not alias_check(y,closed):raise ValueError("Actual output/terminal relation differs.")
    s=io.StringIO(newline="");w=csv.writer(s,lineterminator="\n");w.writerow(OUT_PROBES)
    w.writerows(tuple(format(v,".17g") for v in row) for row in y)
    result=s.getvalue().encode("ascii")
    report={"schema_version":1,"status":"scoped_reference","profile":"len-popp-bus-driver-scoped-causal-reference",
            **metadata(rail,mask,closed,rs),"input_sha256":sha256(data).hexdigest(),"output_sha256":sha256(result).hexdigest(),
            "input_frames":len(x),"output_frames":len(y),"sample_rate_hz":BASE,"input_channels":list(INPUT_HEADER),
            "input_channel_semantics":["cv","gate"],"input_bound_v":MAX_ABS_V,"peak_input_v":float(np.max(abs(x))),
            "peak_output_v":list(np.max(abs(y),axis=0).astype(float)),"host_identity":actual,
            "compiler_qualification":qualification,"script_scope":"fixed AC-deviation six-observation reference; arbitrary waveform not independently certified"}
    destination.parent.mkdir(parents=True,exist_ok=True)
    with TemporaryDirectory(prefix=".bus-driver-run-",dir=destination.parent) as tmp:
        stage=Path(tmp)/"bundle";stage.mkdir()
        (stage/"output.csv").write_bytes(result)
        (stage/"report.json").write_text(json.dumps(report,indent=2,allow_nan=False)+"\n")
        if destination.exists() or destination.is_symlink():raise ValueError("Destination appeared.")
        stage.rename(destination)
    return report
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--rail",type=int,required=True)
    p.add_argument("--jacks",nargs=2,type=int,choices=(0,1),required=True);p.add_argument("--switch",type=int,choices=(0,1),required=True)
    p.add_argument("--source-ohm",type=int,required=True);p.add_argument("--rate",type=int,required=True)
    p.add_argument("--input",type=Path,required=True);p.add_argument("--out",type=Path,required=True);a=p.parse_args()
    print(json.dumps(run(a.rail,tuple(bool(v) for v in a.jacks),bool(a.switch),a.source_ohm,a.rate,a.input,a.out),indent=2,allow_nan=False))
