"""Compile and run the bounded original ideal blend on local four-input voltage CSV."""
import argparse,json,math,os,re,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.build_ideal_loaded_blend_source import members
from scripts.check_loaded_blend_profile_runtime import NATIVE_HOST
from circuit2dsp.loaded_blend_profile import PROFILE_ID,validate_frame

RATE=48000
MAX_BYTES=8*1024*1024
MAX_FRAMES=65536
MAX_V=.1
NUMBER=re.compile(r"[-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][-+]?\d+)?",re.ASCII)

def read_input(path,rate,positions):
    if type(rate)is not int or rate!=RATE:raise ValueError("Explicit 48000 Hz required")
    if not isinstance(positions,(list,tuple))or len(positions)!=2:raise ValueError("Require two electrical fractions")
    validate_frame([0,0,0,0,*positions])
    if path.is_symlink()or not path.is_file():raise ValueError("Require regular local input CSV")
    with path.open("rb")as fp:data=fp.read(MAX_BYTES+1)
    if not data or len(data)>MAX_BYTES:raise ValueError("Require bounded local input CSV")
    try:text=data.decode("ascii")
    except UnicodeDecodeError as e:raise ValueError("Require ASCII CSV")from e
    lines=re.split(r"\r\n|\n|\r",text)
    if lines[-1]=="":lines.pop()
    if len(lines)<2 or len(lines)>MAX_FRAMES+1 or lines[0]!="in1,in2,in3,in4":
        raise ValueError("Require exact four-input header and bounded frames")
    frames=[]
    for line in lines[1:]:
        fields=line.split(",")
        if len(fields)!=4 or any(not NUMBER.fullmatch(v)for v in fields):raise ValueError("Require plain numeric input fields")
        values=[float(v)for v in fields]
        if any(not -MAX_V<=v<=MAX_V for v in values):raise ValueError("Voltage outside ±0.1 V")
        frames.append(validate_frame([*values,*positions]))
    return frames

def run_frames(frames):
    if not isinstance(frames,(tuple,list))or not 1<=len(frames)<=MAX_FRAMES:
        raise ValueError("Require bounded nonempty input frames")
    frames=[validate_frame(row)for row in frames]
    if any(abs(v)>MAX_V for row in frames for v in row[:4]):
        raise ValueError("Voltage outside ±0.1 V")
    source=members()["Circuit.vult"]
    compiler=ROOT/"node_modules/.bin/vultc"
    with tempfile.TemporaryDirectory()as tmp:
        p=Path(tmp);(p/"Circuit.vult").write_bytes(source);(p/"host.cpp").write_text(NATIVE_HOST)
        subprocess.run([compiler,"-ccode","-o","circuit","Circuit.vult"],cwd=p,check=True,capture_output=True,timeout=30)
        subprocess.run(["c++","-O2","-std=c++17","-ffp-contract=off","-I",str(ROOT/"plugins"),"circuit.cpp","host.cpp","-o","host"],
                       cwd=p,check=True,capture_output=True,timeout=30)
        payload="".join(" ".join(f"{v:.17g}"for v in row)+"\n"for row in frames).encode()
        raw=subprocess.check_output([p/"host"],input=payload,timeout=30)
    lines=raw.decode("ascii").splitlines()
    if len(lines)!=len(frames):raise ValueError("Incomplete native output")
    rows=[]
    for line in lines:
        parts=line.split()
        if len(parts)!=2:raise ValueError("Invalid native output row")
        result=[float(v)for v in parts]
        if any(not math.isfinite(v)or abs(v)>.111 for v in result):raise ValueError("Out-of-scope native output")
        rows.append(parts)
    return ("out1,out2\n"+"".join(",".join(row)+"\n"for row in rows)).encode("ascii")

def run(input_path,destination,rate,positions):
    if destination.suffix.lower()!=".csv" or destination.is_symlink()or destination.exists()or not destination.parent.is_dir():
        raise ValueError("Require a new output CSV in an existing directory")
    frames=read_input(input_path,rate,positions)
    data=run_frames(frames)
    # Atomic no-replace output publication; concurrent existing files are not overwritten.
    with tempfile.TemporaryDirectory(dir=destination.parent)as tmp:
        p=Path(tmp)/"complete.csv"
        with p.open("xb")as fp:
            fp.write(data);fp.flush();os.fsync(fp.fileno())
        os.link(p,destination)
    return {"profile_id":PROFILE_ID,"frames":len(frames),"rate":RATE,"latency_samples":0,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--input",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True);p.add_argument("--rate",type=int,required=True)
    p.add_argument("--positions",nargs=2,type=float,required=True);a=p.parse_args()
    try:print(json.dumps(run(a.input,a.out,a.rate,a.positions),sort_keys=True,allow_nan=False))
    except (ValueError,OSError,subprocess.SubprocessError)as e:p.exit(2,"Ideal blend run refused: "+str(e)+"\n")
