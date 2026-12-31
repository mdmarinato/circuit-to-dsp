"""Create deterministic static Vult factory for the bounded ideal profile."""
import argparse,json,subprocess,sys,tempfile
from hashlib import sha256
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from circuit2dsp.loaded_blend_profile import PROFILE_ID,VULT_SOURCE
TARGET=ROOT/"web/ideal-loaded-blend-kernel.js"

def build():
    with tempfile.TemporaryDirectory()as tmp:
        p=Path(tmp)/"Circuit.vult";p.write_text(VULT_SOURCE)
        js=subprocess.check_output([ROOT/"node_modules/.bin/vultc","-jscode",p],text=True,timeout=30)
    if "this.Circuit_route = function"not in js or "this.Circuit_route_ret_1"not in js:
        raise ValueError("Incomplete Vult four-input route")
    return ("// Generated static ideal loaded-blend kernel; no runtime eval.\n"
            "globalThis.idealLoadedBlendKernel = Object.freeze({id:"+json.dumps(PROFILE_ID)+
            ",sourceSha256:"+json.dumps(sha256(VULT_SOURCE.encode()).hexdigest())+
            ",jsSha256:"+json.dumps(sha256(js.encode()).hexdigest())+
            ",create:function(){\n  const e={};\n  (function(){\n"+
            "\n".join(line.rstrip()for line in js.splitlines())+
            "\n  }).call(e);\n  return e;\n}});\n")

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--check",action="store_true");a=p.parse_args()
    output=build()
    if a.check:
        if TARGET.read_text()!=output:raise ValueError("Static ideal loaded blend factory is stale")
    else:TARGET.write_text(output)
    print("Exact static ideal loaded blend kernel verified.")
