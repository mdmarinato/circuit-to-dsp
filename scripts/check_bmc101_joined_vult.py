"""Fixed conditioned ideal FOH gain path compiled in Vult JS and native C++."""
import itertools
import json
import subprocess
import sys
import tempfile
from hashlib import sha256
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_bmc101_joined_transient import coefficients,reference,stimulus,CASES,FRAMES,RATE,LIMIT
from scripts.check_ideal_hp_loop_runtime import JS as HOST_JS,CPP as HOST_CPP,expression
BOUND=3e-5
JS=HOST_JS.replace(">.11",">.00003").replace("4096,x.length-4224","1024,x.length-1152")
CPP=HOST_CPP.replace(">.11f",">.00003f")

def source(case):
    e,p1,g1,g2,load=coefficients(case)
    current=e[:2,3]*RATE;previous=e[:2,2]-current;m=e[:2,:2]
    lines=["// Conditional fixed finite ideal gain path, not hardware.","fun route(input:real) {","  mem s1;","  mem s2;","  mem prior;"]
    for i,n in enumerate(("n1","n2")):
        lines.append(f"  val {n}="+expression([*m[i],previous[i],current[i]],["s1","s2","prior","input"])+";")
    lines += ["  s1=n1;","  s2=n2;","  prior=input;",
              f"  val plus=({p1:.17e})*(input-n1);",f"  val first=({g1:.17e})*(input-n1);",
              f"  val second=({g2:.17e})*(first-n2);",f"  val aud=({load:.17e})*second;",
              "  return (plus,first,second,aud);","}",
              "fun process(x:real):real { val (a,b,c,d)=route(x); return d; }",
              "fun noteOn(note:int,velocity:int,channel:int) {}","fun noteOff(note:int,channel:int) {}","fun controlChange(control:int,value:int,channel:int) {}"]
    return "\n".join(lines)+"\n"

def render(case,u):
    if np.max(abs(u))>BOUND or not np.isfinite(u).all():raise ValueError("Out-of-scope input")
    compiler=ROOT/"node_modules/.bin/vultc";s=source(case)
    with tempfile.TemporaryDirectory()as td:
        p=Path(td);(p/"Circuit.vult").write_text(s)
        js=subprocess.check_output([compiler,"-jscode",p/"Circuit.vult"],text=True,timeout=30)
        j=np.asarray(json.loads(subprocess.check_output(["node","-e",JS],input=json.dumps({"js":js,"x":u.tolist()}).encode(),timeout=30)))
        subprocess.run([compiler,"-ccode","-o","circuit","Circuit.vult"],cwd=p,check=True,capture_output=True,timeout=30)
        (p/"host.cpp").write_text(CPP)
        subprocess.run(["c++","-O2","-std=c++17","-ffp-contract=off","-I",str(ROOT/"plugins"),"circuit.cpp","host.cpp","-o","host"],cwd=p,check=True,capture_output=True,timeout=30)
        payload="".join(f"{v:.17g}\n"for v in u).encode();raw=subprocess.check_output([p/"host"],input=payload,timeout=30)
        if raw!=subprocess.check_output([p/"host"],input=payload,timeout=30):raise ValueError("Native replay differs")
        bad=subprocess.run([p/"host"],input=b".5\n",capture_output=True,timeout=30)
        if bad.returncode!=2 or bad.stdout:raise ValueError("Out-of-scope native input accepted")
        c=np.asarray([[float(v)for v in line.split()]for line in raw.decode().splitlines()])
    if j.shape!=(FRAMES,4)or c.shape!=j.shape or not np.isfinite(j).all()or not np.isfinite(c).all():raise ValueError("Host incomplete")
    return s,j,c

def measure():
    prior=ROOT/"database/source-revision-audits/bmc101-joined-transient-902.json"
    digest=sha256(prior.read_bytes()).hexdigest()
    if digest!="db7271437939bf2e2d3f728d00b271b9f833644827306c0b663ef65861b5888f":raise ValueError("Prior transient receipt differs")
    rows=[]
    for case,kind in itertools.product(CASES,("pulse","multitone")):
        u=stimulus(kind);want=reference(case,u);s,j,c=render(case,u)
        je=float(np.max(abs(j-want)));ce=float(np.max(abs(c-want)))
        rows.append({"case":case,"stimulus":kind,"source_sha256":sha256(s.encode()).hexdigest(),
                     "js_trace_sha256":sha256(j.astype("<f8").tobytes()).hexdigest(),"native_trace_sha256":sha256(c.astype("<f8").tobytes()).hexdigest(),
                     "js_error_v":je,"native_error_v":ce,"js_pass":je<=LIMIT,"native_pass":ce<=LIMIT})
    return {"scope":"BMC101_fixed_ideal_joined_FOH_compiled_Vult_JS_native","prior_transient_sha256":digest,
            "rows":rows,"js_passes":sum(r["js_pass"]for r in rows),"native_passes":sum(r["native_pass"]for r in rows),
            "frames_per_case":FRAMES,"rate_hz":RATE,"limit_v":LIMIT,"input_guard_v":BOUND,
            "actual_TL074_hardware_or_plugin_qualified":False,"whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
