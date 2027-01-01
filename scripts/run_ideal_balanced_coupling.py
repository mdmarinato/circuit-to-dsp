"""Run original generic matched ideal differential C++ Vult on a local voltage CSV."""
import argparse
import json
import math
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.build_ideal_balanced_coupling_source import members, DIFF_LOADS
from scripts.check_ideal_balanced_coupling_runtime import CPP

RATE = 48000
MAX_BYTES = 8*1024*1024
MAX_FRAMES = 65536
NUMBER = re.compile(r"[-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][-+]?\d+)?", re.ASCII)


def validate(samples, rate, load):
    if type(rate) is not int or rate != RATE or type(load) is not int or load not in DIFF_LOADS:
        raise ValueError("Require explicit 48000 Hz and fixed hypothetical load")
    if not isinstance(samples, (list, tuple)) or not 1 <= len(samples) <= MAX_FRAMES:
        raise ValueError("Require bounded nonempty samples")
    if any(type(v) not in (int, float) or not -.1 <= v <= .1 for v in samples) or samples[0] != 0:
        raise ValueError("Require finite +/-0.1 V and zero initial input")
    return list(samples)


def read_input(path, rate, load):
    validate([0], rate, load)
    if path.is_symlink() or not path.is_file():
        raise ValueError("Require regular local input CSV")
    with path.open("rb") as fp:
        raw = fp.read(MAX_BYTES+1)
    if not raw or len(raw)>MAX_BYTES:
        raise ValueError("Require bounded local input CSV")
    try:
        text = raw.decode("ascii")
    except UnicodeDecodeError as e:
        raise ValueError("Require ASCII CSV") from e
    lines = re.split(r"\r\n|\n|\r", text)
    if lines[-1] == "":
        lines.pop()
    if len(lines)<2 or len(lines)>MAX_FRAMES+1 or lines[0]!="in1":
        raise ValueError("Require exact single-input header and bounded rows")
    if any(not NUMBER.fullmatch(v) for v in lines[1:]):
        raise ValueError("Require plain numeric input fields")
    return validate([float(v) for v in lines[1:]], rate, load)


def run_frames(samples, rate, load):
    samples = validate(samples, rate, load)
    code = members()[f"load-{load}/Circuit.vult"]
    compiler = ROOT/"node_modules/.bin/vultc"
    with tempfile.TemporaryDirectory() as tmp:
        p = Path(tmp)
        (p/"Circuit.vult").write_bytes(code)
        (p/"host.cpp").write_text(CPP)
        subprocess.run([compiler,"-ccode","-o","circuit","Circuit.vult"],cwd=p,check=True,capture_output=True,timeout=30)
        subprocess.run(["c++","-O2","-std=c++17","-ffp-contract=off","-I",str(ROOT/"plugins"),"circuit.cpp","host.cpp","-o","host"],
                       cwd=p,check=True,capture_output=True,timeout=30)
        payload = "".join(f"{v:.17g}\n" for v in samples).encode()
        raw = subprocess.check_output([p/"host"],input=payload,timeout=30)
    lines = raw.decode("ascii").splitlines()
    if len(lines)!=len(samples):
        raise ValueError("Incomplete native output")
    rows=[]
    for line in lines:
        fields=line.split()
        if len(fields)!=2:
            raise ValueError("Invalid native output row")
        plus,minus=map(float,fields)
        if not math.isfinite(plus) or not math.isfinite(minus) or plus != -minus or abs(plus)>.201:
            raise ValueError("Invalid matched differential output")
        rows.append(",".join(fields)+"\n")
    return ("positive_V,negative_V\n"+"".join(rows)).encode("ascii")


def run(input_path,destination,rate,load):
    if destination.suffix.lower()!=".csv" or destination.is_symlink() or destination.exists() or not destination.parent.is_dir():
        raise ValueError("Require new output CSV in an existing directory")
    samples=read_input(input_path,rate,load)
    data=run_frames(samples,rate,load)
    with tempfile.TemporaryDirectory(dir=destination.parent) as tmp:
        p=Path(tmp)/"complete.csv"
        with p.open("xb") as fp:
            fp.write(data);fp.flush();os.fsync(fp.fileno())
        os.link(p,destination)
    return {"frames":len(samples),"rate_Hz":RATE,"hypothetical_load_ohm":load,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--input",type=Path,required=True);p.add_argument("--out",type=Path,required=True)
    p.add_argument("--rate",type=int,required=True);p.add_argument("--load-ohm",type=int,required=True)
    a=p.parse_args()
    try:
        print(json.dumps(run(a.input,a.out,a.rate,a.load_ohm),sort_keys=True,allow_nan=False))
    except (ValueError,OSError,subprocess.SubprocessError) as e:
        p.exit(2,"Ideal matched differential run refused: "+str(e)+"\n")
